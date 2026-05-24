# from fastapi.exceptions import HTTPException
# from fastapi import status
from .models import User
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, desc
from .schemas import UserCreateModel, UserUpdateModel
from .utils import generate_password_hash


class UserService:
    async def get_user_by_email(self, email: str, session: AsyncSession):
        statement = select(User).where(User.email == email)

        result = await session.exec(statement)

        user = result.first()

        return user

    async def user_exists(self, email, session: AsyncSession):
        user = await self.get_user_by_email(email, session)

        return True if user is not None else False

    async def create_user(self, user_data: UserCreateModel, session: AsyncSession):
        user_data_dict = user_data.model_dump()

        password = user_data_dict.pop("password")

        new_user = User(
            **user_data_dict, password_hash=generate_password_hash(password)
        )

        session.add(new_user)

        await session.commit()
        await session.refresh(new_user)

        return new_user

    async def get_user(self, user_uid: str, session: AsyncSession):
        statement = select(User).where(User.uid == user_uid)

        result = await session.exec(statement)

        user = result.first()

        return user if user is not None else None

    async def get_all_users(self, session: AsyncSession):
        statement = select(User).order_by(desc(User.created_at))

        result = await session.exec(statement)

        return result.all()

    async def update_user(
        self, user_uid: str, update_data: UserUpdateModel, session: AsyncSession
    ):
        user_to_update = await self.get_user(user_uid, session)

        if user_to_update is not None:
            update_data_dict = update_data.model_dump(exclude_unset=True)
            password = update_data_dict.pop("password", None)

            user_to_update = User(
                **update_data_dict, password_hash=generate_password_hash(password)
            )

            for k, v in update_data_dict.items():
                setattr(user_to_update, k, v)

            await session.commit()

            return user_to_update
        else:
            return None

    async def delete_user(self, user_uid: str, session: AsyncSession):
        user_to_delete = await self.get_user(user_uid, session)

        if user_to_delete is not None:
            await session.delete(user_to_delete)

            await session.commit()

            return {}
        else:
            return None
