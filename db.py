#!/usr/bin/env python
"""This module contains the SQLitePersistence class for the Telegram bot."""
import json
import sqlite3
from typing import Dict, Optional, Any, Union, cast
from pathlib import Path

from telegram.ext import BasePersistence, PersistenceInput, ContextTypes
from telegram.ext._utils.types import BD, CD, UD, CDCData, ConversationDict, ConversationKey


class SQLitePersistence(BasePersistence[UD, CD, BD]):
    """Using SQLite for making your bot persistent.

    This is a simplified version that only stores user_data, as other data types
    (chat_data, bot_data, callback_data, conversations) are not used in this bot.

    Attention:
        The interface provided by this class is intended to be accessed exclusively by
        :class:`~telegram.ext.Application`. Calling any of the methods below manually might
        interfere with the integration of persistence into :class:`~telegram.ext.Application`.

    Args:
        database_path (:obj:`str` | :obj:`pathlib.Path`): The path to the SQLite database file.
        store_data (:class:`~telegram.ext.PersistenceInput`, optional): Specifies which kinds of
            data will be saved by this persistence instance. By default, all available kinds of
            data will be saved.
        context_types (:class:`telegram.ext.ContextTypes`, optional): Pass an instance
            of :class:`telegram.ext.ContextTypes` to customize the types used in the
            ``context`` interface. If not passed, the defaults documented in
            :class:`telegram.ext.ContextTypes` will be used.
        update_interval (:obj:`int` | :obj:`float`, optional): The
            :class:`~telegram.ext.Application` will update
            the persistence in regular intervals. This parameter specifies the time (in seconds) to
            wait between two consecutive runs of updating the persistence. Defaults to 60 seconds.

    Attributes:
        database_path (:obj:`str` | :obj:`pathlib.Path`): The path to the SQLite database file.
        store_data (:class:`~telegram.ext.PersistenceInput`): Specifies which kinds of data will
            be saved by this persistence instance.
        context_types (:class:`telegram.ext.ContextTypes`): Container for the types used
            in the ``context`` interface.
    """

    __slots__ = (
        "database_path",
        "context_types",
        "_conn",
    )

    def __init__(
        self,
        database_path: Union[str, Path],
        store_data: Optional[PersistenceInput] = None,
        context_types: Optional[ContextTypes[Any, UD, CD, BD]] = None,
        update_interval: float = 60,
    ):
        super().__init__(store_data=store_data, update_interval=update_interval)
        self.database_path = Path(database_path)
        self.context_types = cast(
            ContextTypes[Any, UD, CD, BD], context_types or ContextTypes()
        )
        self._conn = None
        self._setup_database()

    def _setup_database(self) -> None:
        """Set up the necessary tables in the database."""
        conn = self._get_conn()
        cursor = conn.cursor()

        # Create only the user_data table as it's the only one used
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_data (
                user_id INTEGER PRIMARY KEY,
                data TEXT NOT NULL
            )
            """
        )
        conn.commit()

    def _get_conn(self) -> sqlite3.Connection:
        """Get a database connection, creating one if it doesn't exist."""
        if self._conn is None:
            self._conn = sqlite3.connect(self.database_path)
        return self._conn

    async def get_user_data(self) -> Dict[int, UD]:
        """Returns the user_data from the database if it exists or an empty dict.

        Returns:
            Dict[:obj:`int`, :obj:`dict`]: The restored user data.
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, data FROM user_data")
        result = {}
        for user_id, data in cursor.fetchall():
            result[user_id] = json.loads(data)
        return result

    async def get_chat_data(self) -> Dict[int, CD]:
        """Returns an empty dict as chat_data is not used.

        Returns:
            Dict[:obj:`int`, :obj:`dict`]: Empty dict.
        """
        return {}

    async def get_bot_data(self) -> BD:
        """Returns an empty dict as bot_data is not used.

        Returns:
            :obj:`dict`: Empty bot data.
        """
        return self.context_types.bot_data()

    async def get_callback_data(self) -> Optional[CDCData]:
        """Returns None as callback_data is not used.

        Returns:
            Optional[CDCData]: None.
        """
        return None

    async def get_conversations(self, name: str) -> ConversationDict:
        """Returns an empty dict as conversations are not used.

        Args:
            name (:obj:`str`): The handler's name.

        Returns:
            :obj:`dict`: Empty dict.
        """
        return {}

    async def update_user_data(self, user_id: int, data: UD) -> None:
        """Will update the user_data in the database.

        Args:
            user_id (:obj:`int`): The user the data might have been changed for.
            data (:obj:`dict`): The :attr:`telegram.ext.Application.user_data` ``[user_id]``.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        # Convert data to JSON string
        data_str = json.dumps(data)

        # Use INSERT OR REPLACE to handle both insert and update cases
        cursor.execute(
            """
            INSERT OR REPLACE INTO user_data (user_id, data)
            VALUES (?, ?)
            """,
            (user_id, data_str)
        )

        conn.commit()

    async def update_chat_data(self, chat_id: int, data: CD) -> None:
        """No-op as chat_data is not used.

        Args:
            chat_id (:obj:`int`): The chat the data might have been changed for.
            data (:obj:`dict`): The :attr:`telegram.ext.Application.chat_data` ``[chat_id]``.
        """
        pass

    async def update_bot_data(self, data: BD) -> None:
        """No-op as bot_data is not used.

        Args:
            data (:obj:`dict`): The :attr:`telegram.ext.Application.bot_data`.
        """
        pass

    async def update_callback_data(self, data: CDCData) -> None:
        """No-op as callback_data is not used.

        Args:
            data (CDCData): The relevant data to restore :class:`telegram.ext.CallbackDataCache`.
        """
        pass

    async def update_conversation(
        self, name: str, key: ConversationKey, new_state: Optional[object]
    ) -> None:
        """No-op as conversations are not used.

        Args:
            name (:obj:`str`): The handler's name.
            key (:obj:`tuple`): The key the state is changed for.
            new_state (:class:`object`): The new state for the given key.
        """
        pass

    async def drop_chat_data(self, chat_id: int) -> None:
        """No-op as chat_data is not used.

        Args:
            chat_id (:obj:`int`): The chat id to delete from the persistence.
        """
        pass

    async def drop_user_data(self, user_id: int) -> None:
        """Will delete the specified user_data from the database.

        Args:
            user_id (:obj:`int`): The user id to delete from the persistence.
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_data WHERE user_id = ?", (user_id,))
        conn.commit()

    async def refresh_user_data(self, user_id: int, user_data: UD) -> None:
        """Does nothing.

        .. seealso:: :meth:`telegram.ext.BasePersistence.refresh_user_data`
        """
        pass

    async def refresh_chat_data(self, chat_id: int, chat_data: CD) -> None:
        """Does nothing.

        .. seealso:: :meth:`telegram.ext.BasePersistence.refresh_chat_data`
        """
        pass

    async def refresh_bot_data(self, bot_data: BD) -> None:
        """Does nothing.

        .. seealso:: :meth:`telegram.ext.BasePersistence.refresh_bot_data`
        """
        pass

    async def flush(self) -> None:
        """Will commit any pending database transactions."""
        if self._conn:
            self._conn.commit()

    def close(self) -> None:
        """Close the database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
