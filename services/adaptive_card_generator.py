import json
from typing import Optional

from services.rating_scale_service import RatingScaleService


class AdaptiveCardGenerator:
    def __init__(self, connection_string: str):
        self._rating_scale_service = RatingScaleService(connection_string)

    async def create_survey_card_async(
        self,
        question: str,
        type: str,
        survey_id: int,
        conversation_id: str,
        email: str,
        survey_category: str,
        card_type: str,
        max_question_reached: bool,
        scale_id: Optional[str] = None
    ) -> dict:
        submit_button_name = "Submit" if max_question_reached else "Next"
        question = question.replace('"', "'")

        # Condition 1: Handle Text input
        if card_type == "Text":
            adaptive_card_json = f"""
{{
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "type": "AdaptiveCard",
    "version": "1.2",
    "body": [
        {{
            "type": "TextBlock",
            "text": "{question}",
            "wrap": true,
            "weight": "bolder"
        }},
        {{
            "type": "Input.Text",
            "id": "response",
            "placeholder": "Type your response here",
            "isRequired": true,
            "errorMessage": "Please enter a response before proceeding"
        }}
    ],
    "actions": [
        {{
            "type": "Action.Submit",
            "title": "{submit_button_name}",
            "data": {{
                "action": "surveysubmit",
                "surveyId": "{survey_id}",
                "surveyType": "{type}",
                "currentSurveyIndex": "{survey_id}",
                "conversationId": "{conversation_id}",
                "userEmail": "{email}",
                "category": "{survey_category}"
            }}
        }}
    ]
}}"""

        # Condition 2: Hardcoded choices for existing surveys
        elif card_type != "Text" and survey_category == "SEM" and not scale_id:
            adaptive_card_json = f"""
{{
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "type": "AdaptiveCard",
    "version": "1.2",
    "body": [
        {{
            "type": "TextBlock",
            "text": "{question}",
            "wrap": true,
            "weight": "bolder"
        }},
        {{
            "type": "Input.ChoiceSet",
            "id": "rating",
            "style": "expanded",
            "choices": [
                {{ "title": "Strongly agree", "value": "Strongly agree" }},
                {{ "title": "Agree", "value": "Agree" }},
                {{ "title": "Neutral", "value": "Neutral" }},
                {{ "title": "Disagree", "value": "Disagree" }},
                {{ "title": "Strongly disagree", "value": "Strongly disagree" }}
            ],
            "placeholder": "Select a rating",
            "isRequired": true,
            "errorMessage": "Please select a rating before proceeding"
        }}
    ],
    "actions": [
        {{
            "type": "Action.Submit",
            "title": "{submit_button_name}",
            "data": {{
                "action": "surveysubmit",
                "surveyId": "{survey_id}",
                "surveyType": "{type}",
                "currentSurveyIndex": "{survey_id}",
                "conversationId": "{conversation_id}",
                "userEmail": "{email}",
                "category": "{survey_category}"
            }}
        }}
    ]
}}"""

        # Condition 4: Yes or No options with reasons
        elif scale_id in ("00000000-0000-0000-0000-000000000000", "11111111-1111-1111-1111-111111111111"):
            if scale_id == "11111111-1111-1111-1111-111111111111":
                reason_placeholder = "Leave blank if you selected 'No'"
            else:
                reason_placeholder = "Leave blank if you selected 'Yes'"

            adaptive_card_json = f"""
{{
  "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
  "type": "AdaptiveCard",
  "version": "1.2",
  "body": [
    {{
      "type": "TextBlock",
      "text": "{question}",
      "wrap": true,
      "weight": "bolder"
    }},
    {{
      "type": "Input.ChoiceSet",
      "id": "rating",
      "style": "expanded",
      "isRequired": true,
      "errorMessage": "Please select an option",
      "choices": [
        {{ "title": "Yes", "value": "Yes" }},
        {{ "title": "No", "value": "No" }}
      ]
    }},
    {{
      "type": "Input.Text",
      "id": "reasons",
      "isMultiline": true,
      "placeholder": "{reason_placeholder}",
      "maxLength": 500
    }}
  ],
  "actions": [
    {{
      "type": "Action.Submit",
      "title": "{submit_button_name}",
      "data": {{
        "action": "surveysubmit",
        "surveyId": "{survey_id}",
        "surveyType": "{type}",
        "currentSurveyIndex": "{survey_id}",
        "conversationId": "{conversation_id}",
        "userEmail": "{email}",
        "category": "{survey_category}"
      }}
    }}
  ]
}}"""

        # Condition 3: Dynamic choices fetched from the database
        elif scale_id and scale_id not in ("00000000-0000-0000-0000-000000000000", "11111111-1111-1111-1111-111111111111"):
            scale_with_choices = await self._rating_scale_service.get_scale_with_choices_by_id(scale_id)

            if not scale_with_choices or not scale_with_choices.Choices:
                raise Exception(f"No choices found for ScaleId: {scale_id}")

            choices_json = json.dumps([
                {"title": choice.ChoiceTitle, "value": choice.ChoiceValue}
                for choice in scale_with_choices.Choices
            ])

            adaptive_card_json = f"""
{{
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "type": "AdaptiveCard",
    "version": "1.2",
    "body": [
        {{
            "type": "TextBlock",
            "text": "{question}",
            "wrap": true,
            "weight": "bolder"
        }},
        {{
            "type": "Input.ChoiceSet",
            "id": "rating",
            "style": "expanded",
            "choices": {choices_json},
            "placeholder": "Select a rating",
            "isRequired": true,
            "errorMessage": "Please select a rating before proceeding"
        }}
    ],
    "actions": [
        {{
            "type": "Action.Submit",
            "title": "{submit_button_name}",
            "data": {{
                "action": "surveysubmit",
                "surveyId": "{survey_id}",
                "surveyType": "{type}",
                "currentSurveyIndex": "{survey_id}",
                "conversationId": "{conversation_id}",
                "userEmail": "{email}",
                "category": "{survey_category}"
            }}
        }}
    ]
}}"""

        else:
            raise Exception("Invalid parameters: Unable to determine the card type or source of choices.")

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_altrua_ticket_card(
        self,
        type_of_issue: str,
        category: str,
        subject: str,
        description: str,
        session_id: str
    ) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Please review the details below and add your phone number before submitting. Once you confirm, an actual ticket will be created in Altrua.",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Request Type: {type_of_issue}",
            "wrap": true,
            "weight": "bolder"
        }},"""

        if type_of_issue == "Service Request":
            adaptive_card_json += f"""
        {{
            "type": "Input.ChoiceSet",
            "id": "category",
            "style": "compact",
            "value": "{category}",
            "choices": [
                {{ "title": "Access Card", "value": "Access Card" }},
                {{ "title": "Compensation", "value": "Compensation" }},
                {{ "title": "F&F", "value": "F&F" }},
                {{ "title": "Form 16", "value": "Form 16" }},
                {{ "title": "Health Checkup Letter", "value": "Health Checkup Letter" }},
                {{ "title": "Income Tax", "value": "Income Tax" }},
                {{ "title": "Joining Bonus / Retention Bonus", "value": "Joining Bonus / Retention Bonus" }},
                {{ "title": "Marriage Gift", "value": "Marriage Gift" }},
                {{ "title": "Medical Insurance", "value": "Medical Insurance" }},
                {{ "title": "No Deues Clearance", "value": "No Deues Clearance" }},
                {{ "title": "Payroll", "value": "Payroll" }},
                {{ "title": "PDC", "value": "PDC" }},
                {{ "title": "PF", "value": "PF" }},
                {{ "title": "Refferal Bonus", "value": "Refferal Bonus" }},
                {{ "title": "Relieving & Exp Letter", "value": "Relieving & Exp Letter" }},
                {{ "title": "Resignation", "value": "Resignation" }},
                {{ "title": "Sodexo Meal Card", "value": "Sodexo Meal Card" }},
                {{ "title": "Visa", "value": "Visa" }},
                {{ "title": "VPP", "value": "VPP" }},
                {{ "title": "Work From Home", "value": "Work From Home" }}
            ],
            "isRequired": true,
            "errorMessage": "Selecting a request type is required."
        }}"""
        else:
            adaptive_card_json += f"""
        {{
            "type": "Input.ChoiceSet",
            "id": "category",
            "style": "compact",
            "value": "{category}",
            "choices": [
                {{ "title": "Time Sheet Issue", "value": "Time Sheet Issue" }},
                {{ "title": "SonataOne Login Issue", "value": "SonataOne Login Issue" }},
                {{ "title": "Project Allocation Issue", "value": "Project Allocation Issue" }},
                {{ "title": "End User Support  Incident (User Previlage)", "value": "End User Support  Incident (User Previlage)" }},
                {{ "title": "Server", "value": "Server" }},
                {{ "title": "HR", "value": "HR" }}
            ],
            "isRequired": true,
            "errorMessage": "Selecting a request type is required."
        }}"""

        adaptive_card_json += f"""
        ,
        {{
            "type": "Input.Text",
            "value": "{subject}",
            "id": "subject",
            "label": "Subject",
            "isRequired": true,
            "errorMessage": "Subject is required."
        }},
        {{
            "type": "Input.Text",
            "value": "{description}",
            "id": "description",
            "label": "Description",
            "isMultiline": true,
            "maxLength": 500,
            "wrap": true,
            "isRequired": true,
            "errorMessage": "Description is required."
        }},
        {{
            "type": "Input.Text",
            "placeholder": "Phone Number",
            "id": "phoneNumber",
            "label": "Phone Number",
            "style": "Tel",
            "isRequired": true,
            "errorMessage": "Phone Number is required"
        }},
        {{
            "type": "ColumnSet",
            "columns": [
                {{
                    "type": "Column",
                    "width": "stretch",
                    "items": [
                        {{
                            "type": "ActionSet",
                            "actions": [
                                {{
                                    "type": "Action.Submit",
                                    "title": "Submit",
                                    "data": {{
                                        "action": "altrua",
                                        "subAction": "altruaTicketSubmit",
                                        "sessionId": "{session_id}",
                                        "typeOfIssue": "{type_of_issue}"
                                    }}
                                }}
                            ],
                            "horizontalAlignment": "Left"
                        }}
                    ]
                }},
                {{
                    "type": "Column",
                    "width": "stretch",
                    "items": [
                        {{
                            "type": "ActionSet",
                            "actions": [
                                {{
                                    "type": "Action.Submit",
                                    "title": "Cancel",
                                    "data": {{
                                        "action": "altrua",
                                        "subAction": "cancel",
                                        "sessionId": "{session_id}"
                                    }}
                                }}
                            ],
                            "horizontalAlignment": "Right"
                        }}
                    ]
                }},
                {{
                    "type": "Column",
                    "width": "stretch",
                    "items": [
                        {{
                            "type": "ActionSet",
                            "actions": [
                                {{
                                    "type": "Action.Submit",
                                    "title": "Create a fresh ticket",
                                    "data": {{
                                        "action": "altrua",
                                        "subAction": "altruaCreateFreshTicket",
                                        "sessionId": "{session_id}"
                                    }}
                                }}
                            ],
                            "horizontalAlignment": "Left"
                        }}
                    ]
                }}
            ]
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_altrua_ticket_blank_card(self, session_id: str) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Altrua Ticket"
        }},
        {{
            "type": "Input.ChoiceSet",
            "id": "category",
            "style": "expanded",
            "choices": [
                {{ "title": "Hardware", "value": "Hardware" }},
                {{ "title": "Network", "value": "Network" }},
                {{ "title": "Software", "value": "Software" }},
                {{ "title": "Security", "value": "Security" }},
                {{ "title": "Server", "value": "Server" }},
                {{ "title": "Others", "value": "Others" }}
            ]
        }},
        {{
            "type": "Input.Text",
            "placeholder": "Subject",
            "id": "subject",
            "label": "Subject"
        }},
        {{
            "type": "Input.Text",
            "placeholder": "Description",
            "id": "description",
            "label": "Description",
            "isMultiline": true,
            "maxLength": 500,
            "wrap": true
        }},
        {{
            "type": "Input.Text",
            "placeholder": "Phone Number",
            "id": "phoneNumber",
            "label": "Phone Number",
            "style": "Tel",
            "isRequired": true,
            "errorMessage": "Phone Number is required"
        }},
        {{
            "type": "ColumnSet",
            "columns": [
                {{
                    "type": "Column",
                    "width": "stretch",
                    "items": [
                        {{
                            "type": "ActionSet",
                            "actions": [
                                {{
                                    "type": "Action.Submit",
                                    "title": "Submit",
                                    "data": {{
                                        "action": "altrua",
                                        "subAction": "altruaBlankTicketSubmit",
                                        "sessionId": "{session_id}"
                                    }}
                                }}
                            ],
                            "horizontalAlignment": "Left"
                        }}
                    ]
                }},
                {{
                    "type": "Column",
                    "width": "stretch",
                    "items": [
                        {{
                            "type": "ActionSet",
                            "actions": [
                                {{
                                    "type": "Action.Submit",
                                    "title": "Cancel",
                                    "data": {{
                                        "action": "altrua",
                                        "subAction": "altruaBlankTicketCancel",
                                        "sessionId": "{session_id}"
                                    }}
                                }}
                            ],
                            "horizontalAlignment": "Right"
                        }}
                    ]
                }}
            ]
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_ticket_submitted_card(
        self,
        type: str,
        category: str,
        subject: str,
        description: str,
        phone_number: str,
        ticket_id: str
    ) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Altrua Ticket Created"
        }},
        {{
            "type": "TextBlock",
            "text": "Ticket ID: {ticket_id}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Category: {category}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Subject: {subject}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Description: {description}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Phone Number: {phone_number}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Request Type: {type}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "weight": "Bolder",
            "text": "You will receive a confirmation email with the ticket details, status updates, and further information.",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "weight": "Bolder",
            "color": "Good",
            "text": "Your ticket has been created successfully!",
            "wrap": true
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_ticket_cancelled_card(self) -> dict:
        adaptive_card_json = """
{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Altrua Ticket Creation Cancelled"
        },
        {
            "type": "TextBlock",
            "weight": "Bolder",
            "color": "Warning",
            "text": "You have cancelled the ticket creation.",
            "wrap": true
        }
    ]
}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_request_type_card(self, session_id: str) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Please choose the request type from the options below and click 'Next' to continue.",
            "wrap": true
        }},
        {{
            "type": "Input.ChoiceSet",
            "id": "typeOfIssue",
            "style": "compact",
            "value": "Service Request",
            "choices": [
                {{ "title": "Service Request", "value": "Service Request" }},
                {{ "title": "Report an issue", "value": "Report an issue" }}
            ],
            "isRequired": true,
            "errorMessage": "Selecting an issue is required."
        }}
    ],
    "actions": [
        {{
            "type": "Action.Submit",
            "title": "Next",
            "data": {{
                "action": "altrua",
                "subAction": "altruaselectTypeOfIssue",
                "sessionId": "{session_id}"
            }}
        }},
        {{
            "type": "Action.Submit",
            "title": "Cancel",
            "data": {{
                "action": "altrua",
                "subAction": "cancel",
                "sessionId": "{session_id}"
            }}
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_employee_request_card(self, type_of_issue: str, session_id: str) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Please choose the request type from the options below and click 'Next' to continue.",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Request Type: {type_of_issue}",
            "wrap": true,
            "size": "Medium",
            "weight": "Bolder"
        }},
        {{
            "type": "Input.ChoiceSet",
            "id": "category",
            "style": "compact",
            "value": "Access Card",
            "choices": [
                {{ "title": "Access Card", "value": "Access Card" }},
                {{ "title": "Compensation", "value": "Compensation" }},
                {{ "title": "F&F", "value": "F&F" }},
                {{ "title": "Form 16", "value": "Form 16" }},
                {{ "title": "Health Checkup Letter", "value": "Health Checkup Letter" }},
                {{ "title": "Income Tax", "value": "Income Tax" }},
                {{ "title": "Joining Bonus / Retention Bonus", "value": "Joining Bonus / Retention Bonus" }},
                {{ "title": "Marriage Gift", "value": "Marriage Gift" }},
                {{ "title": "Medical Insurance", "value": "Medical Insurance" }},
                {{ "title": "No Deues Clearance", "value": "No Deues Clearance" }},
                {{ "title": "Payroll", "value": "Payroll" }},
                {{ "title": "PDC", "value": "PDC" }},
                {{ "title": "PF", "value": "PF" }},
                {{ "title": "Refferal Bonus", "value": "Refferal Bonus" }},
                {{ "title": "Relieving & Exp Letter", "value": "Relieving & Exp Letter" }},
                {{ "title": "Resignation", "value": "Resignation" }},
                {{ "title": "Sodexo Meal Card", "value": "Sodexo Meal Card" }},
                {{ "title": "Visa", "value": "Visa" }},
                {{ "title": "VPP", "value": "VPP" }},
                {{ "title": "Work From Home", "value": "Work From Home" }}
            ],
            "isRequired": true,
            "errorMessage": "Selecting an request type is required."
        }}
    ],
    "actions": [
        {{
            "type": "Action.Submit",
            "title": "Next",
            "data": {{
                "action": "altrua",
                "subAction": "altruaselectEmployeeRequest",
                "sessionId": "{session_id}",
                "typeOfIssue": "{type_of_issue}"
            }}
        }},
        {{
            "type": "Action.Submit",
            "title": "Cancel",
            "data": {{
                "action": "altrua",
                "subAction": "cancel",
                "sessionId": "{session_id}"
            }}
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_category_card(
        self,
        type_of_issue: str,
        session_id: str,
        employee_request: Optional[str] = None
    ) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Please choose the category that best fits your issue from the options below and click 'Next' to continue.",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Request Type {type_of_issue}",
            "wrap": true
        }}"""

        if employee_request:
            adaptive_card_json += f""",
        {{
            "type": "TextBlock",
            "text": "Request Type: {employee_request}",
            "wrap": true
        }}"""

        adaptive_card_json += f""",
        {{
            "type": "Input.ChoiceSet",
            "id": "category",
            "style": "compact",
            "value": "Time Sheet Issue",
            "choices": [
                {{ "title": "End User Support Incident (User Previlage)", "value": "End User Support Incident (User Previlage)" }},
                {{ "title": "HR", "value": "HR" }},
                {{ "title": "Project Allocation Issue", "value": "Project Allocation Issue" }},
                {{ "title": "SonataOne Login Issue", "value": "SonataOne Login Issue" }},
                {{ "title": "Time Sheet Issue", "value": "Time Sheet Issue" }}
            ],
            "isRequired": true,
            "errorMessage": "Selecting a category is required."
        }}
    ],
    "actions": [
        {{
            "type": "Action.Submit",
            "title": "Next",
            "data": {{
                "action": "altrua",
                "subAction": "altruaselectCategory",
                "sessionId": "{session_id}",
                "typeOfIssue": "{type_of_issue}",
                "category": "{employee_request}"
            }}
        }},
        {{
            "type": "Action.Submit",
            "title": "Cancel",
            "data": {{
                "action": "altrua",
                "subAction": "cancel",
                "sessionId": "{session_id}"
            }}
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_subject_description_card(
        self,
        type_of_issue: str,
        category: str,
        session_id: str
    ) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Please provide the subject and description of your issue."
        }},
        {{
            "type": "TextBlock",
            "text": "Request Type: {type_of_issue}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "text": "Category: {category}",
            "wrap": true
        }},
        {{
            "type": "Input.Text",
            "id": "subject",
            "label": "Subject",
            "isRequired": true,
            "errorMessage": "Subject is required."
        }},
        {{
            "type": "Input.Text",
            "id": "description",
            "label": "Description",
            "isMultiline": true,
            "isRequired": true,
            "errorMessage": "Description is required."
        }}
    ],
    "actions": [
        {{
            "type": "Action.Submit",
            "title": "Next",
            "data": {{
                "action": "altrua",
                "subAction": "addSubjectDescription",
                "sessionId": "{session_id}",
                "category": "{category}",
                "typeOfIssue": "{type_of_issue}"
            }}
        }},
        {{
            "type": "Action.Submit",
            "title": "Cancel",
            "data": {{
                "action": "altrua",
                "subAction": "cancel",
                "sessionId": "{session_id}"
            }}
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_selected_type_of_issue_card(self, issue: str) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Thank you!"
        }},
        {{
            "type": "TextBlock",
            "text": "You have selected the following Issue: ",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "{issue}",
            "wrap": true
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_selected_employee_request(self, employee_request: str) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Thank you!"
        }},
        {{
            "type": "TextBlock",
            "text": "You have selected the following Request Type: ",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "{employee_request}",
            "wrap": true
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_selected_category_card(self, category: str) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Thank you!"
        }},
        {{
            "type": "TextBlock",
            "text": "You have selected the following category: ",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "{category}",
            "wrap": true
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }

    def create_entered_details_card(self, subject: str, description: str) -> dict:
        adaptive_card_json = f"""
{{
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.3",
    "body": [
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Thank you!"
        }},
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Subject: {subject}",
            "wrap": true
        }},
        {{
            "type": "TextBlock",
            "size": "Medium",
            "weight": "Bolder",
            "text": "Description: {description}",
            "wrap": true
        }}
    ]
}}"""

        return {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.loads(adaptive_card_json)
        }