# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.

import sys
import traceback
from datetime import datetime

from aiohttp import web
from aiohttp.web import Request, Response
from botbuilder.core import TurnContext
from botbuilder.core.integration import aiohttp_error_middleware
from botbuilder.integration.aiohttp import CloudAdapter, ConfigurationBotFrameworkAuthentication
from botbuilder.schema import Activity, ActivityTypes

from bots import TeamsConversationBot
from config import DefaultConfig
from controllers.survey_controller import SurveysController

CONFIG = DefaultConfig()

# Create adapter.
# See https://aka.ms/about-bot-adapter to learn more about how bots work.
ADAPTER = CloudAdapter(ConfigurationBotFrameworkAuthentication(CONFIG))


# Catch-all for errors.
async def on_error(context: TurnContext, error: Exception):
    # This check writes out errors to console log .vs. app insights.
    # NOTE: In production environment, you should consider logging this to Azure
    #       application insights.
    print(f"\n [on_turn_error] unhandled error: {error}", file=sys.stderr)
    traceback.print_exc()

    # Send a message to the user
    await context.send_activity("The bot encountered an error or bug.")
    await context.send_activity(
        "To continue to run this bot, please fix the bot source code."
    )
    # Send a trace activity if we're talking to the Bot Framework Emulator
    if context.activity.channel_id == "emulator":
        # Create a trace activity that contains the error object
        trace_activity = Activity(
            label="TurnError",
            name="on_turn_error Trace",
            timestamp=datetime.utcnow(),
            type=ActivityTypes.trace,
            value=f"{error}",
            value_type="https://www.botframework.com/schemas/error",
        )
        # Send a trace activity, which will be displayed in Bot Framework Emulator
        await context.send_activity(trace_activity)


ADAPTER.on_turn_error = on_error

# Create the Bot
BOT = TeamsConversationBot(CONFIG, ADAPTER)

# Create Survey Controller
SURVEY_CONTROLLER = SurveysController(CONFIG, ADAPTER)

# Listen for incoming requests on /api/messages.
async def messages(req: Request) -> Response:
    return await ADAPTER.process(req, BOT)


APP = web.Application(middlewares=[aiohttp_error_middleware])
APP.router.add_post("/api/messages", messages)



async def trigger_survey(req):
    data = await req.json()
    result = await SURVEY_CONTROLLER.trigger_survey(data)
    return web.json_response(result)


async def get_responses(req):
    try:
        category = req.match_info.get("category")
        result = await SURVEY_CONTROLLER.fetch_all_user_responses(category)
        return web.json_response(result)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)
    
async def get_questions(req):
    try:
        result = await SURVEY_CONTROLLER.get_all_survey_questions()
        return web.json_response(result)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)
    
async def create_or_update_survey(req):
    try:
        data = await req.json()
        result = await SURVEY_CONTROLLER.create_or_update_survey(data)
        return web.json_response(result)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)
    
async def create_or_update_config(req):
    try:
        data = await req.json()
        result = await SURVEY_CONTROLLER.create_or_update_survey_trigger_config(data)
        return web.json_response(result)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)
    
async def get_configs(req):
    try:
        result = await SURVEY_CONTROLLER.get_all_survey_trigger_configs()
        return web.json_response(result)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)

APP.router.add_get("/api/surveys/responses/{category}", get_responses)
APP.router.add_get("/api/surveys/questions", get_questions)
APP.router.add_post("/api/surveys/create-or-update", create_or_update_survey)
APP.router.add_post("/api/surveys/create-or-update-surveyconfig", create_or_update_config)
APP.router.add_get("/api/surveys/get-configs", get_configs)
APP.router.add_post("/api/surveys/trigger", trigger_survey)


if __name__ == "__main__":
    try:
        web.run_app(APP, host="localhost", port=CONFIG.PORT)
    except Exception as error:
        raise error
