from fastapi import APIRouter, Depends, status
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import List
import uuid
from datetime import timedelta, datetime

from .schemas import UserCreateModel, UserModel, UserUpdateModel, UserLoginModel
from .models import User
from .service import UserService
from trial.db.main import get_session
from .utils import create_access_token, decode_token, verify_password
from trial.auth.dependencies import AccessTokenBearer, RefreshTokenBearer
from trial.db.redis import add_jti_to_blocklist

auth_router = APIRouter()
user_service = UserService()
access_token_bearer = AccessTokenBearer()

REFRESH_TOKEN_EXPIRY = 2
#


@auth_router.post(
    "/signup", response_model=UserModel, status_code=status.HTTP_201_CREATED
)
async def create_user_account(
    user_data: UserCreateModel, session: AsyncSession = Depends(get_session)
):
    email = user_data.email

    user_exists = await user_service.user_exists(email, session)

    if user_exists:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User with {email} mail already exists!",
        )

    new_user = await user_service.create_user(user_data, session)

    return new_user


@auth_router.post("/login")
async def login_users(
    login_data: UserLoginModel, session: AsyncSession = Depends(get_session)
):
    email = login_data.email
    password = login_data.password

    user = await user_service.get_user_by_email(email, session)

    if user is not None:
        password_valid = verify_password(password, user.password_hash)

        if password_valid:
            access_token = create_access_token(
                user_data={"email": user.email, "user_uid": str(user.uid)}
            )
            refresh_token = create_access_token(
                user_data={"email": user.email, "user_uid": str(user.uid)},
                refresh=True,
                expiry=timedelta(days=REFRESH_TOKEN_EXPIRY),
            )

            return JSONResponse(
                content={
                    "message": "login successful",
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "user": {"email": user.email, "uid": str(user.uid)},
                }
            )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN, detail="Invalid Email or Password"
    )


@auth_router.post("/logout")
async def revoke_token(token_details: dict = Depends(AccessTokenBearer())):

    jti = token_details["jti"]

    await add_jti_to_blocklist(jti)

    return JSONResponse(
        content={"message": "Logout successfully"}, status_code=status.HTTP_200_OK
    )


@auth_router.post("/refresh_token")
async def get_new_access_token(token_details: dict = Depends(RefreshTokenBearer())):
    expiry_timestamp = token_details["exp"]

    if datetime.fromtimestamp(expiry_timestamp) > datetime.now():
        new_access_token = create_access_token(user_data=token_details["user"])
        return JSONResponse(content={"access_token": new_access_token})
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token"
    )


@auth_router.get("/user", response_model=List[User])
async def get_all_users(session: AsyncSession = Depends(get_session)):
    users = await user_service.get_all_users(session)
    return users


@auth_router.get(
    "/user/{user_uid}", response_model=User, status_code=status.HTTP_200_OK
)
async def get_users(user_uid: str, session: AsyncSession = Depends(get_session)):
    user = await user_service.get_user(user_uid, session=session)

    if user:
        return user
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found!"
        )


@auth_router.patch("/user/{user_uid}", response_model=User)
async def update_user(
    user_uid: str,
    update_data: UserUpdateModel,
    session: AsyncSession = Depends(get_session),
) -> dict:
    updated_user = await user_service.update_user(user_uid, update_data, session)

    if updated_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found!"
        )
    else:
        return updated_user


@auth_router.delete("/user/{user_uid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_uid: str, session: AsyncSession = Depends(get_session)):
    user_to_delete = await user_service.delete_user(user_uid, session)

    if user_to_delete is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found!"
        )
    else:
        return {}
