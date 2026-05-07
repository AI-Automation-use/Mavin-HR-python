from typing import TypeVar, Generic, List, Optional, Type
from azure.data.tables.aio import TableServiceClient, TableClient
from azure.data.tables import UpdateMode
from azure.core.exceptions import HttpResponseError
from config import DefaultConfig

T = TypeVar("T")


class TableRepository(Generic[T]):
    def __init__(self, entity_class: Type[T], config: DefaultConfig):
        self._entity_class = entity_class
        self._table_name = f"{entity_class.__name__}s"
        self._conn_str = config.AZURE_STORAGE_CONNECTION_STRING

    async def _get_client(self) -> TableClient:
        async with TableServiceClient.from_connection_string(self._conn_str) as service_client:
            await service_client.create_table_if_not_exists(self._table_name)
        return TableClient.from_connection_string(
            conn_str=self._conn_str,
            table_name=self._table_name
        )

    async def get_all(self) -> List[T]:
        """Equivalent to GetAsync()"""
        client = await self._get_client()
        result = []
        async for entity in client.list_entities():
            result.append(self._entity_class.from_entity(entity))
        return result

    async def get_by_partition_key(self, partition_key: str) -> List[T]:
        """Equivalent to GetAsync(string partitionKey)"""
        client = await self._get_client()
        result = []
        query_filter = f"PartitionKey eq '{partition_key}'"
        async for entity in client.query_entities(query_filter):
            result.append(self._entity_class.from_entity(entity))
        return result

    async def get(self, partition_key: str, row_key: str) -> Optional[T]:
        """Equivalent to GetAsync(string pKey, string rKey)"""
        client = await self._get_client()
        entity = await client.get_entity(
            partition_key=partition_key,
            row_key=row_key
        )
        return self._entity_class.from_entity(entity)

    async def upsert(self, item: T) -> Optional[T]:
        """Equivalent to UpsertAsync(T item) - returns None on any failure"""
        try:
            client = await self._get_client()
            entity = item.to_entity()
            await client.upsert_entity(entity=entity, mode=UpdateMode.MERGE)
            return await self.get(entity["PartitionKey"], entity["RowKey"])
        except Exception as ex:
            print(f"Upsert failed: {ex}")
            return None

    async def delete(self, partition_key: str, row_key: str) -> bool:
        """Equivalent to DeleteAsync(string pKey, string rKey)"""
        try:
            client = await self._get_client()
            await client.delete_entity(
                partition_key=partition_key,
                row_key=row_key
            )
            return True
        except HttpResponseError as ex:
            raise Exception(ex.message)

    async def delete_bulk(self, partition_key: str) -> bool:
        """Equivalent to DeleteBulkAsync(string pKey) - page-by-page with 100 per page"""
        response = True
        query_filter = f"PartitionKey eq '{partition_key}'"
        try:
            client = await self._get_client()
            async for page in client.query_entities(
                query_filter,
                results_per_page=100,
                select=["RowKey"]
            ).by_page():
                print("This is a new page!")
                async for entity in page:
                    try:
                        await client.delete_entity(
                            partition_key=partition_key,
                            row_key=entity["RowKey"]
                        )
                    except HttpResponseError:
                        response = False
        except Exception as ex:
            print(f"Bulk delete error: {str(ex)}")
            response = False
        return response