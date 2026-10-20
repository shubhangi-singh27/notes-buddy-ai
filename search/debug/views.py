from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from search.debug.serializers import DebugQuerySerializer
from search.debug.services import run_debug_pipeline

class DebugQueryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DebugQuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        question = validated_data.get("question")
        result = run_debug_pipeline(
            user=request.user,
            question=question,
            config=validated_data
        )

        return Response(result, status=status.HTTP_200_OK)