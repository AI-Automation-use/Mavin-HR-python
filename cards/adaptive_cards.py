"""
Adaptive card JSON builders — mirrors AdaptiveCardGenerator.cs / HRBot.cs inline cards.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from botbuilder.schema import Attachment


def consent_card() -> Dict[str, Any]:
    """
    Disclaimer / consent card shown before first GPT response.
    Submit action: { "action": "submitAgreement", "agree": "true"/"false" }
    """
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.2",
        "body": [
            {
                "type": "TextBlock",
                "text": "Disclaimer",
                "weight": "Bolder",
                "size": "Medium",
            },
            {
                "type": "TextBlock",
                "text": (
                    "This application uses Generative AI powered by Large Language Models. "
                    "While it strives for accuracy, outputs are algorithm-based and may not "
                    "always reflect real-world scenarios accurately."
                ),
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": (
                    "Users are encouraged to exercise caution and critical thinking when "
                    "interpreting and acting upon the generated outputs."
                ),
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "User Responsibility",
                "weight": "Bolder",
                "size": "Medium",
            },
            {
                "type": "TextBlock",
                "text": (
                    "You are responsible for verifying the accuracy and appropriateness of "
                    "generated outputs before using them for any purpose."
                ),
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "Ethical Considerations",
                "weight": "Bolder",
                "size": "Medium",
            },
            {
                "type": "TextBlock",
                "text": (
                    "Please use this application responsibly and consider the potential "
                    "ethical implications of using AI-generated content."
                ),
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "By using this application, you acknowledge and agree to the following:",
                "weight": "Bolder",
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "• You understand the limitations and potential risks associated with using Generative AI.",
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "• You will not rely solely on the outputs for important decisions or actions.",
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "• You will not hold the application or its creators liable for any damages resulting from use of generated outputs.",
                "wrap": True,
            },
            {
                "type": "Input.Toggle",
                "title": "I agree with the Conditions",
                "id": "agree",
                "value": "false",
            },
            {
                "type": "TextBlock",
                "text": "Please check the box and click Submit to continue using Mavin. Thank you.",
                "weight": "Bolder",
                "wrap": True,
            },
        ],
        "actions": [
            {
                "type": "Action.Submit",
                "title": "Submit",
                "data": {"action": "submitAgreement"},
            }
        ],
    }


def feedback_card(chat_id: str) -> Dict[str, Any]:
    """
    Feedback card appended after every AI response.
    Submit action: { "action": "submitFeedback", "uniqueId": chat_id,
                     "likeDislike": "like"/"dislike", "rating": "1-5", "feedback": "..." }
    """
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.2",
        "body": [
            {
                "type": "ActionSet",
                "actions": [
                    {
                        "type": "Action.ToggleVisibility",
                        "title": "Instructions to improve the response",
                        "targetElements": ["rulesSection"],
                    }
                ],
            },
            {
                "type": "Container",
                "id": "rulesSection",
                "isVisible": False,
                "items": [
                    {
                        "type": "TextBlock",
                        "text": "- Make sure to provide correct and valid English sentences.",
                        "wrap": True,
                    },
                    {
                        "type": "TextBlock",
                        "text": "- Make sure to maintain proper grammar and punctuation.",
                        "wrap": True,
                    },
                    {
                        "type": "TextBlock",
                        "text": "- Avoid asking questions in incomplete sentences.",
                        "wrap": True,
                    },
                ],
            },
            {
                "type": "TextBlock",
                "text": "Was this response from the BOT helpful?",
                "wrap": True,
            },
            {
                "type": "Input.ChoiceSet",
                "id": "likeDislike",
                "style": "expanded",
                "choices": [
                    {"title": "Yes", "value": "like"},
                    {"title": "No", "value": "dislike"},
                ],
            },
            {
                "type": "TextBlock",
                "text": "Please rate how well the Bot answered your question.",
                "wrap": True,
            },
            {
                "type": "Input.ChoiceSet",
                "id": "rating",
                "style": "compact",
                "placeholder": "Select a rating",
                "choices": [
                    {"title": str(i), "value": str(i)} for i in range(1, 6)
                ],
            },
            {
                "type": "Input.Text",
                "id": "feedback",
                "isMultiline": True,
                "placeholder": "Please let us know how we can improve the Bot.",
            },
        ],
        "actions": [
            {
                "type": "Action.Submit",
                "title": "Submit Feedback",
                "data": {"action": "submitFeedback", "uniqueId": chat_id},
            }
        ],
    }


def proactive_text_card(message_text: str) -> Dict[str, Any]:
    """Plain adaptive card used for anniversary / manager notification messages."""
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.2",
        "body": [
            {
                "type": "TextBlock",
                "text": message_text,
                "wrap": True,
                "weight": "Bolder",
            }
        ],
    }


def proactive_image_card(message_text: str, base64_image: str) -> Dict[str, Any]:
    """Hero card with base64 image used for birthday wishes."""
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.2",
        "body": [
            {
                "type": "Image",
                "url": f"data:image/png;base64,{base64_image}",
                "size": "Large",
                "horizontalAlignment": "Center",
            },
            {
                "type": "TextBlock",
                "text": message_text,
                "wrap": True,
                "weight": "Bolder",
                "horizontalAlignment": "Center",
            },
        ],
    }


def to_attachment(card: Dict[str, Any]) -> Attachment:
    """Wrap a card dict into a properly typed Bot Framework Attachment object."""
    return Attachment(
        content_type="application/vnd.microsoft.card.adaptive",
        content=card,
    )
