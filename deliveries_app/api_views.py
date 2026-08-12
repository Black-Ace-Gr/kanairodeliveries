from rest_framework import generics
from rest_framework.permissions import AllowAny
from .models import Station
from .serializers import StationSerializer

class StationListView(generics.ListAPIView):
    queryset = Station.objects.filter(is_active=True)
    serializer_class = StationSerializer
    permission_classes = [AllowAny]   # required, since default is JWT-only
    authentication_classes = []       # skip JWT check for this public endpoint