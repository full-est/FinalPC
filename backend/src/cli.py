"""Служебные команды.

    python -m src.cli create-admin --email admin@example.com --password 'secret123'

Если пользователь с таким email уже есть — он получает роль администратора
(пароль при этом не меняется). Иначе создаётся новый администратор.
"""

import argparse
import asyncio
import sys

from pydantic import ValidationError

from src.api.auth.schemas import RegisterRequest
from src.api.auth.security import get_password_hasher
from src.api.users.repository import UserRepository
from src.core.database.connection import async_session_factory, engine
from src.core.models import User, UserRole


async def create_admin(email: str, password: str, full_name: str | None) -> str:
    data = RegisterRequest(email=email, password=password, full_name=full_name)

    async with async_session_factory() as session:
        users = UserRepository(session)
        user = await users.get_by_email(data.email)
        if user is not None:
            user.role = UserRole.ADMIN
            user.is_active = True
            result = f"Пользователь {data.email} назначен администратором"
        else:
            await users.add(
                User(
                    email=data.email,
                    hashed_password=get_password_hasher().hash(data.password),
                    full_name=data.full_name,
                    role=UserRole.ADMIN,
                )
            )
            result = f"Создан администратор {data.email}"
        await session.commit()

    await engine.dispose()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m src.cli")
    commands = parser.add_subparsers(dest="command", required=True)

    admin = commands.add_parser("create-admin", help="создать администратора или повысить существующего")
    admin.add_argument("--email", required=True)
    admin.add_argument("--password", required=True)
    admin.add_argument("--full-name")

    args = parser.parse_args()
    if args.command == "create-admin":
        try:
            print(asyncio.run(create_admin(args.email, args.password, args.full_name)))
        except ValidationError as exc:
            sys.exit(f"Некорректные данные:\n{exc}")


if __name__ == "__main__":
    main()
