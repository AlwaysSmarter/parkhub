# -*- coding: utf-8 -*-
#############################################################################
#
#    thinkIT ring SRL
#
#    Copyright (C) 2025-TODAY thinkIT ring SRL(<https://think-it.ro>)
#    Author: Radu Ichim (radu.ichim@think-it.ro)
#
#    Modified from Cybrosys Technologies(<https://www.cybrosys.com>)
#    Initial Author: Sruthi Pavithran (odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
"""
JWT utility functions for creating and verifying tokens.
Each user's token is signed with their personal API key for better security.
"""

import jwt
from datetime import datetime, timedelta

# JWT configuration
JWT_ALGORITHM = 'HS256'
JWT_EXP_DELTA_SECONDS = 3600  # Token expires in 1 hour

def create_jwt_token(user):
    """
    Create a JWT token for the given user.
    The token is signed with the user's personal API key.

    Args:
        user: res.users record (must have an api_key)

    Returns:
        str: Encoded JWT token
    """
    if not user.api_key:
        raise Exception("User has no API key")

    payload = {
        'user_id': user.id,
        'exp': datetime.utcnow() + timedelta(seconds=JWT_EXP_DELTA_SECONDS)
    }

    return jwt.encode(payload, user.api_key, algorithm=JWT_ALGORITHM)

def verify_jwt_token(token, env):
    """
    Verify a JWT token by extracting user_id and verifying the signature using the user's API key.

    Args:
        token (str): JWT token to verify
        env: Odoo environment

    Returns:
        dict: Decoded payload if valid, else None
    """
    try:
        # Decode without verifying to extract the user_id
        unverified = jwt.decode(token, options={"verify_signature": False})
        user_id = unverified.get("user_id")
        if not user_id:
            return None

        # Fetch the user to retrieve their API key
        user = env['res.users'].sudo().browse(user_id)
        if not user or not user.api_key:
            return None

        # Verify the token using the user's API key
        payload = jwt.decode(token, user.api_key, algorithms=[JWT_ALGORITHM])
        return payload

    except jwt.ExpiredSignatureError:
        # Token has expired
        return None
    except jwt.InvalidTokenError:
        # Token is invalid
        return None
