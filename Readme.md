*Tech Used*
1.Python
2.Django
3.Django REST Framework
4.JWT (SimpleJWT)
5.Swagger for API docs

*How to run the project*
1. Create virtual environment
python -m venv venv

2. Activate it
Windows:
.\venv\Scripts\Activate.ps1

3. Install requirements
pip install -r requirements.txt

4. Run migrations
python manage.py makemigrations
python manage.py migrate

5. Create superuser
python manage.py createsuperuser

6. Start server
python manage.py runserver

*API Docs (Swagger)*

You can check and test all APIs here:
http://127.0.0.1:8000/swagger/

*Authentication (JWT)*
Login:
POST /api/login/
{
  "username": "test",
  "password": "123456"
}

*API Endpoints*
Auth
POST /api/signup/
POST /api/login/
POST /api/token/refresh/

*Movies & Shows*
GET /api/movies/
GET /api/movies/<id>/shows/

*Booking*
POST /api/shows/<id>/book/
POST /api/bookings/<id>/cancel/
GET /api/my-bookings/

*Rules / Logic*
1.Can’t book the same seat twice
2.Can’t book more seats than available
3.Cancelling a booking frees the seat
4.Users can’t cancel another user’s booking
5.Added basic retry logic for booking if two people try same seat at same time