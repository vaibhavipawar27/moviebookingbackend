from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from .models import Movie, Show, Booking
from .serializers import (SignupSerializer, MovieSerializer, ShowSerializer, BookingSerializer)

class SignupView(generics.CreateAPIView):
    serializer_class = SignupSerializer
    permission_classes = [permissions.AllowAny]

class MovieListView(generics.ListAPIView):
    queryset = Movie.objects.all()
    serializer_class = MovieSerializer
    permission_classes = [permissions.AllowAny]

class MovieShowsView(generics.ListAPIView):
    serializer_class = ShowSerializer
    permission_classes = [permissions.AllowAny]
    def get_queryset(self):
        movie_id = self.kwargs.get("pk")
        return Show.objects.filter(movie_id=movie_id)

class BookSeatView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, id):
        """
        Request body: {"seat_number": <int>}
        Implements retry logic to handle concurrent booking attempts.
        """
        user = request.user
        seat_number = request.data.get("seat_number")

        # Validate seat_number type early
        try:
            seat_number = int(seat_number)
        except (TypeError, ValueError):
            return Response({"detail": "seat_number must be an integer"}, status=status.HTTP_400_BAD_REQUEST)

        max_retries = 3
        base_sleep = 0.05  # seconds

        for attempt in range(max_retries):
            try:
                with transaction.atomic():
                    # Lock the show row to reduce race conditions
                    show = get_object_or_404(Show.objects.select_for_update(), pk=id)

                    # Validate seat range
                    if seat_number < 1 or seat_number > show.total_seats:
                        return Response({"detail": f"seat_number must be between 1 and {show.total_seats}"},
                                        status=status.HTTP_400_BAD_REQUEST)

                    # Prevent overbooking by counting already booked seats
                    booked_count = Booking.objects.filter(show=show, status="booked").count()
                    if booked_count >= show.total_seats:
                        return Response({"detail": "Show is fully booked"}, status=status.HTTP_400_BAD_REQUEST)

                    # Try to create booking (unique_together on show+seat_number prevents double booking)
                    booking = Booking.objects.create(user=user, show=show, seat_number=seat_number, status="booked")

                    serializer = BookingSerializer(booking)
                    return Response(serializer.data, status=status.HTTP_201_CREATED)

            except IntegrityError:
                # Seat already booked by another concurrent transaction
                if attempt < max_retries - 1:
                    # exponential backoff with jitter
                    sleep_time = base_sleep * (2 ** attempt)
                    # small jitter
                    sleep_time = sleep_time + (0.01 * (attempt + 1))
                    time.sleep(sleep_time)
                    continue
                else:
                    return Response({"detail": "Seat already booked"}, status=status.HTTP_400_BAD_REQUEST)

            except Exception as e:
                # Generic fallback
                return Response({"detail": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # If loop exits without response (shouldn't happen), return generic error
        return Response({"detail": "Could not complete booking"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
class CancelBookingView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    @transaction.atomic
    def post(self, request, id):
        booking = get_object_or_404(Booking.objects.select_for_update(), pk=id)
        if booking.user != request.user:
            return Response({"detail": "You cannot cancel someone else's booking"}, status=status.HTTP_403_FORBIDDEN)
        if booking.status == "cancelled":
            return Response({"detail": "Booking already cancelled"}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = "cancelled"
        booking.save()
        return Response({"detail": "Booking cancelled"}, status=status.HTTP_200_OK)

class MyBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).order_by("-created_at")
