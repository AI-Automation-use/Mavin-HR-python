#!/usr/bin/env python3
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.

import os

""" Bot Configuration """


class DefaultConfig:
    """ Bot Configuration """

    PORT = 3978
    APP_ID = ""
    APP_PASSWORD = "" #os.environ.get("MicrosoftAppPassword", "")
    APP_TYPE = "" #os.environ.get("MicrosoftAppType", "")
    APP_TENANTID = "" #os.environ.get("MicrosoftAppTenantId", "")
    AZURE_STORAGE_CONNECTION_STRING = "" #os.environ.get("AzureStorageConnectionString", "")
    DOC_VIEWER_URL = "https://orange-mushroom-06ab88e00.3.azurestaticapps.net?url="