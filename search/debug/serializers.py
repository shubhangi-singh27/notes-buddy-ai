from rest_framework import serializers

class DebugQuerySerializer(serializers.Serializer):
    question = serializers.CharField()
    rewrite_query = serializers.BooleanField(default=True)
    rerank = serializers.BooleanField(default=True)
    compression = serializers.BooleanField(default=True)
    llm_compression = serializers.BooleanField(default=True)

    top_k = serializers.IntegerField(default=8)
    vector_limit = serializers.IntegerField(default=20)
    fts_limit = serializers.IntegerField(default=20)

    vector_weight = serializers.FloatField(default=0.7)
    fts_weight = serializers.FloatField(default=0.3)

    def validate(self, data):
        vector_weight = data.get("vector_weight", 0.7)
        fts_weight = data.get("fts_weight", 0.3)

        if vector_weight < 0 or fts_weight < 0:
            raise serializers.ValidationError("Vector and FTS weights must be non-negative")
        
        if vector_weight == 0 and fts_weight == 0:
            raise serializers.ValidationError("At least one retrieval weight must be positive.")

        if data["top_k"] <= 0:
            raise serializers.ValidationError("top_k must be greater than 0.")

        return data