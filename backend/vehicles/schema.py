from drf_spectacular.extensions import OpenApiSerializerExtension


class ListingUpdateSchema(OpenApiSerializerExtension):
    target_class = "vehicles.serializers.ListingUpdateSerializer"

    def map_serializer(self, auto_schema, direction):
        schema = auto_schema._map_serializer(self.target, direction, bypass_extensions=True)
        # PATCH changes are optional, but the optimistic-lock revision is mandatory.
        schema["required"] = ["revision"]
        return schema
