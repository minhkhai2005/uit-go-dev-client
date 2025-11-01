# client.py
import requests
import json
import os
from dotenv import load_dotenv
from typing import Optional, Dict

# Load environment variables
load_dotenv()

# Firebase configuration
FIREBASE_API_KEY = os.getenv("FIREBASE_API_KEY")
FIREBASE_AUTH_URL = "https://identitytoolkit.googleapis.com/v1/accounts"
USER_API_BASE_URL = os.getenv("USER_API_BASE_URL", "http://127.0.0.1:8000")
TRIP_API_BASE_URL = os.getenv("TRIP_API_BASE_URL", "http://127.0.0.1:8001")
DRIVER_API_BASE_URL = os.getenv("DRIVER_API_BASE_URL", "http://127.0.0.1:8002")

# Store current user session
current_user = None
id_token = None
refresh_token = None


class Colors:
    """Console colors for better UX"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


def print_success(message):
    print(f"{Colors.OKGREEN}✓ {message}{Colors.ENDC}")


def print_error(message):
    print(f"{Colors.FAIL}✗ {message}{Colors.ENDC}")


def print_info(message):
    print(f"{Colors.OKCYAN}ℹ {message}{Colors.ENDC}")


def print_header(message):
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'=' * 60}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{message.center(60)}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'=' * 60}{Colors.ENDC}\n")


def firebase_sign_up(email: str, password: str) -> Dict:
    """Sign up a new user with Firebase using REST API"""
    url = f"{FIREBASE_AUTH_URL}:signUp?key={FIREBASE_API_KEY}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }
    
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        return response.json()
    else:
        error_data = response.json()
        error_message = error_data.get("error", {}).get("message", "Unknown error")
        raise Exception(error_message)


def firebase_sign_in(email: str, password: str) -> Dict:
    """Sign in an existing user with Firebase using REST API"""
    url = f"{FIREBASE_AUTH_URL}:signInWithPassword?key={FIREBASE_API_KEY}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }
    
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        return response.json()
    else:
        error_data = response.json()
        error_message = error_data.get("error", {}).get("message", "Unknown error")
        raise Exception(error_message)


def firebase_refresh_token(refresh_tok: str) -> Dict:
    """Refresh the ID token using refresh token"""
    url = f"https://securetoken.googleapis.com/v1/token?key={FIREBASE_API_KEY}"
    payload = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_tok
    }
    
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception("Failed to refresh token")


def sign_up():
    """Sign up a new user with Firebase"""
    global current_user, id_token, refresh_token
    
    print_header("SIGN UP")
    
    email = input("Enter email: ").strip()
    password = input("Enter password: ").strip()
    confirm_password = input("Confirm password: ").strip()
    
    if password != confirm_password:
        print_error("Passwords do not match!")
        return
    
    if len(password) < 6:
        print_error("Password must be at least 6 characters!")
        return
    
    try:
        # Create user in Firebase
        print_info("Creating Firebase account...")
        user = firebase_sign_up(email, password)
        
        current_user = user
        id_token = user['idToken']
        refresh_token = user['refreshToken']
        
        print_success(f"Firebase account created successfully!")
        print_info(f"User ID: {user['localId']}")
        
        # Now create user in your API
        full_name = input("Enter your full name: ").strip()
        phone_number = input("Enter phone number (optional): ").strip() or None
        
        user_data = {
            "email": email,
            "full_name": full_name,
            "phone_number": phone_number,
            "firebase_uid": user['localId']
        }
        
        print_info("Creating user profile in API...")
        response = requests.post(
            f"{USER_API_BASE_URL}/users/",
            json=user_data,
            headers={"Authorization": f"Bearer {id_token}"}
        )
        
        if response.status_code == 201:
            print_success("User profile created successfully!")
            print_info(f"Profile: {json.dumps(response.json(), indent=2)}")
        else:
            print_error(f"Failed to create user profile: {response.text}")
            
    except Exception as e:
        error_message = str(e)
        if "EMAIL_EXISTS" in error_message:
            print_error("Email already exists!")
        elif "WEAK_PASSWORD" in error_message:
            print_error("Password is too weak!")
        elif "INVALID_EMAIL" in error_message:
            print_error("Invalid email format!")
        else:
            print_error(f"Sign up failed: {error_message}")


def sign_in():
    """Sign in an existing user"""
    global current_user, id_token, refresh_token
    
    print_header("SIGN IN")
    
    email = input("Enter email: ").strip()
    password = input("Enter password: ").strip()
    
    try:
        print_info("Signing in...")
        user = firebase_sign_in(email, password)
        
        current_user = user
        id_token = user['idToken']
        refresh_token = user['refreshToken']
        
        print_success(f"Signed in successfully!")
        print_info(f"User ID: {user['localId']}")
        print_info(f"Email: {user['email']}")
        
    except Exception as e:
        error_message = str(e)
        if "EMAIL_NOT_FOUND" in error_message:
            print_error("Email not found!")
        elif "INVALID_PASSWORD" in error_message or "INVALID_LOGIN_CREDENTIALS" in error_message:
            print_error("Invalid email or password!")
        elif "USER_DISABLED" in error_message:
            print_error("This account has been disabled!")
        else:
            print_error(f"Sign in failed: {error_message}")

def get_my_profile():
    """Get current user's profile from API using Firebase UID"""
    if not id_token or not current_user:
        print_error("Please sign in first!")
        return None
    
    try:
        firebase_uid = current_user.get('localId')
        print_info(f"Fetching profile for Firebase UID: {firebase_uid}...")
        
        # Use the new, direct endpoint
        response = requests.get(
            f"{USER_API_BASE_URL}/users/by_firebase_uid/{firebase_uid}",
            headers={"Authorization": f"Bearer {id_token}"}
        )
        
        if response.status_code == 200:
            my_user = response.json()
            print_success("Your profile found:")
            print(json.dumps(my_user, indent=2))
            return my_user
        elif response.status_code == 404:
            print_error("Your user profile not found in database!")
            return None
        elif response.status_code == 403:
            print_error("Access denied.")
            return None
        else:
            print_error(f"Failed to fetch profile: {response.text}")
            return None
            
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return None

def get_all_users():
    """Get all users from API"""
    if not id_token:
        print_error("Please sign in first!")
        return
    
    try:
        print_info("Fetching all users...")
        response = requests.get(
            f"{USER_API_BASE_URL}/users/",
            headers={"Authorization": f"Bearer {id_token}"}
        )
        
        if response.status_code == 200:
            users = response.json()
            print_success(f"Found {len(users)} users:")
            for user in users:
                print(f"\n  ID: {user['id']}")
                print(f"  Name: {user['full_name']}")
                print(f"  Email: {user['email']}")
                print(f"  Role: {user['role']}")
                print(f"  Active: {user['is_active']}")
        elif response.status_code == 401:
            print_error("Authentication failed. Please sign in again.")
        else:
            print_error(f"Failed to fetch users: {response.text}")
            
    except Exception as e:
        print_error(f"Error: {str(e)}")


def get_user_by_id():
    """Get a specific user by ID"""
    if not id_token:
        print_error("Please sign in first!")
        return
    
    user_id = input("Enter user ID: ").strip()
    
    try:
        print_info(f"Fetching user {user_id}...")
        response = requests.get(
            f"{USER_API_BASE_URL}/users/{user_id}",
            headers={"Authorization": f"Bearer {id_token}"}
        )
        
        if response.status_code == 200:
            user = response.json()
            print_success("User found:")
            print(json.dumps(user, indent=2))
        elif response.status_code == 404:
            print_error("User not found!")
        elif response.status_code == 401:
            print_error("Authentication failed. Please sign in again.")
        else:
            print_error(f"Failed to fetch user: {response.text}")
            
    except Exception as e:
        print_error(f"Error: {str(e)}")


def update_user():
    """Update current user's profile"""
    if not id_token or not current_user:
        print_error("Please sign in first!")
        return
    
    user_id = input("Enter user ID to update: ").strip()
    
    print("\nLeave blank to keep current value:")
    full_name = input("New full name: ").strip()
    phone_number = input("New phone number: ").strip()
    
    update_data = {}
    if full_name:
        update_data["full_name"] = full_name
    if phone_number:
        update_data["phone_number"] = phone_number
    
    if not update_data:
        print_error("No data to update!")
        return
    
    try:
        print_info("Updating user...")
        response = requests.put(
            f"{USER_API_BASE_URL}/users/{user_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {id_token}"}
        )
        
        if response.status_code == 200:
            print_success("User updated successfully!")
            print(json.dumps(response.json(), indent=2))
        elif response.status_code == 401:
            print_error("Authentication failed. Please sign in again.")
        elif response.status_code == 403:
            print_error("Access denied. You can only update your own profile.")
        else:
            print_error(f"Failed to update user: {response.text}")
            
    except Exception as e:
        print_error(f"Error: {str(e)}")


def create_driver_profile():
    """Create a driver profile for current user"""
    if not id_token or not current_user:
        print_error("Please sign in first!")
        return
    
    # First, get the user's internal UUID
    print_info("Fetching your user profile...")
    my_profile = get_my_profile()
    
    if not my_profile:
        print_error("Could not find your user profile. Please contact support.")
        return
    
    user_id = my_profile['id']  # This is the internal UUID
    print_info(f"Your internal user ID: {user_id}")
    
    license_number = input("\nEnter license number: ").strip()
    
    if not license_number:
        print_error("License number is required!")
        return
    
    driver_data = {
        "license_number": license_number
    }
    
    try:
        print_info("Creating driver profile...")
        response = requests.post(
            f"{USER_API_BASE_URL}/users/{user_id}/driver-profile/",
            json=driver_data,
            headers={"Authorization": f"Bearer {id_token}"}
        )
        
        if response.status_code == 201:
            print_success("Driver profile created successfully!")
            print(json.dumps(response.json(), indent=2))
        elif response.status_code == 401:
            print_error("Authentication failed. Please sign in again.")
        elif response.status_code == 403:
            print_error("Access denied. You can only create profile for yourself.")
        else:
            print_error(f"Failed to create driver profile: {response.text}")
            
    except Exception as e:
        print_error(f"Error: {str(e)}")


def refresh_id_token():
    """Refresh the ID token"""
    global id_token, refresh_token
    
    if not refresh_token:
        print_error("No refresh token available. Please sign in again.")
        return
    
    try:
        print_info("Refreshing token...")
        result = firebase_refresh_token(refresh_token)
        id_token = result['id_token']
        refresh_token = result['refresh_token']
        print_success("Token refreshed successfully!")
    except Exception as e:
        print_error(f"Failed to refresh token: {str(e)}")


def sign_out():
    """Sign out current user"""
    global current_user, id_token, refresh_token
    
    current_user = None
    id_token = None
    refresh_token = None
    print_success("Signed out successfully!")


def show_current_user():
    """Display current user information"""
    if current_user and id_token:
        print_info(f"Logged in as: {current_user.get('email', 'Unknown')}")
        print_info(f"Firebase UID: {current_user.get('localId', 'Unknown')}")
        print_info(f"Token expires in: {current_user.get('expiresIn', 'Unknown')} seconds")
        
        # Fetch and display internal user ID from API
        try:
            firebase_uid = current_user.get('localId', 'Unknown')
            
            # Use the new, direct endpoint
            response = requests.get(
                f"{USER_API_BASE_URL}/users/by_firebase_uid/{firebase_uid}",
                headers={"Authorization": f"Bearer {id_token}"}
            )
            
            if response.status_code == 200:
                # The response is now a single user object, not a list
                user_data = response.json()
                print_info(f"Internal User ID (UUID): {user_data.get('id', 'Unknown')}")
                print_info(f"Full Name: {user_data.get('full_name', 'N/A')}")
                print_info(f"Phone: {user_data.get('phone_number', 'N/A')}")
                print_info(f"Role: {user_data.get('role', 'N/A')}")
                print_info(f"Active: {user_data.get('is_active', 'Unknown')}")
            elif response.status_code == 404:
                print_error("User profile not found in API database.")
            else:
                print_error(f"Could not fetch user profile from API. Status: {response.status_code}")
                
        except Exception as e:
            print_error(f"Error fetching profile: {str(e)}")
    else:
        print_error("Not signed in!")

def update_location():
    """Update user's location as either a driver or passenger"""
    global id_token, current_user, DRIVER_API_BASE_URL
    
    if not id_token or not current_user:
        print_error("Please sign in first!")
        return

    # 1. Get the user's internal UUID by fetching their profile
    #    (This talks to the User API on API_BASE_URL)
    print_info("Fetching your user profile to get internal ID...")
    my_profile = get_my_profile() 
    
    if not my_profile:
        print_error("Could not find your user profile. Cannot update location.")
        return
    
    user_id = my_profile.get('id')
    if not user_id:
        print_error("Your profile was found but is missing the 'id' field.")
        return
        
    print_info(f"Using internal User ID: {user_id}")

    # 2. Get user's intended role for this update
    role = ""
    while role not in ['1', '2']:
        role = input("Are you updating as a (1) Driver or (2) Passenger? [1/2]: ").strip()
    
    # 3. Get coordinates
    try:
        lat = float(input("Enter latitude (e.g., 40.7128): ").strip())
        lng = float(input("Enter longitude (e.g., -74.0060): ").strip())
    except ValueError:
        print_error("Invalid input. Latitude and longitude must be numbers.")
        return
    
    payload = {"lat": lat, "lng": lng}
    
    try:
        if role == '1':
            # --- Update as Driver ---
            # This calls the endpoint from main.py (Driver API)
            print_info(f"Updating driver location for {user_id}...")
            
            response = requests.post(
                f"{DRIVER_API_BASE_URL}/drivers/{user_id}/location", 
                json=payload
            )
            
            if response.status_code == 200:
                response_data = response.json()
                if response_data.get("status") == "offline":
                     print_warning("Location not updated. Driver is 'offline'.")
                     print_info("Set your driver status to 'online' first.")
                else:
                     print_success(f"Driver location updated: {response_data.get('status')}")
            elif response.status_code == 404:
                print_error("Driver not found on the location service (main.py).")
            else:
                print_error(f"Failed to update driver location: {response.status_code} - {response.text}")
        
        elif role == '2':
            # --- Update as Passenger ---
            # This calls the endpoint from main.py (Driver API)
            print_info(f"Updating passenger location for {user_id}...")
            
            response = requests.post(
                f"{DRIVER_API_BASE_URL}/passenger/location?passenger_id={user_id}",
                json=payload
            )
            
            if response.status_code == 200:
                print_success("Passenger location updated successfully!")
            else:
                print_error(f"Failed to update passenger location: {response.status_code} - {response.text}")

    except requests.exceptions.RequestException as e:
        # This is where your original error was caught
        print_error(f"A connection error occurred: {e}")
    except Exception as e:
        print_error(f"An unexpected error occurred: {e}")

def update_driver_status():
    """Set the driver's status to 'online' or 'offline'"""
    global id_token, current_user, DRIVER_API_BASE_URL
    
    if not id_token or not current_user:
        print_error("Please sign in first!")
        return

    # 1. Get the user's internal UUID
    print_info("Fetching your user profile to get internal ID...")
    my_profile = get_my_profile() 
    
    if not my_profile:
        print_error("Could not find your user profile. Cannot update status.")
        return
    
    user_id = my_profile.get('id')
    if not user_id:
        print_error("Your profile was found but is missing the 'id' field.")
        return
        
    print_info(f"Using internal User ID: {user_id}")

    # 2. Get desired status
    status = ""
    while status not in ['1', '2']:
        status = input("Set status to (1) Online or (2) Offline? [1/2]: ").strip()
    
    payload = {}
    
    try:
        if status == '1':
            # --- Going Online ---
            # This endpoint requires lat/lng to go online
            print_info("To go online, you must provide your current location.")
            lat = float(input("Enter latitude (e.g., 40.7128): ").strip())
            lng = float(input("Enter longitude (e.g., -74.0060): ").strip())
            service = input("Enter service type (e.g., 'standard', 'premium') [standard]: ").strip() or "standard"
            
            payload = {
                "status": "online",
                "lat": lat,
                "lng": lng,
                "service_type": service
            }
            
        elif status == '2':
            # --- Going Offline ---
            payload = {"status": "offline"}

        # 3. Call the status endpoint in main.py
        print_info(f"Setting status to '{payload['status']}'...")
        response = requests.post(
            f"{DRIVER_API_BASE_URL}/drivers/{user_id}/status", 
            json=payload
        )
        
        if response.status_code == 200:
            print_success(f"Driver status updated: {response.json().get('status')}")
        elif response.status_code == 400:
            print_error(f"Bad request: {response.text}")
        else:
            print_error(f"Failed to update status: {response.status_code} - {response.text}")

    except ValueError:
        print_error("Invalid input. Latitude and longitude must be numbers.")
    except requests.exceptions.RequestException as e:
        print_error(f"A connection error occurred: {e}")
    except Exception as e:
        print_error(f"An unexpected error occurred: {e}")

def request_a_trip():
    """Request a new trip and find the nearest drivers."""
    global id_token, current_user, TRIP_API_BASE_URL, DRIVER_API_BASE_URL
    
    if not id_token or not current_user:
        print_error("Please sign in first!")
        return

    # 1. Get the user's internal UUID (passenger_id)
    print_info("Fetching your user profile...")
    my_profile = get_my_profile() 
    
    if not my_profile:
        print_error("Could not find your user profile. Cannot request trip.")
        return
    
    passenger_id = my_profile.get('id')
    if not passenger_id:
        print_error("Your profile is missing the 'id' field. Cannot request trip.")
        return
        
    print_info(f"Requesting trip as Passenger ID: {passenger_id}")

    # 2. Get trip details from user
    start_address = input(f"{Colors.BOLD}Enter Start Address: {Colors.ENDC}").strip()
    end_address = input(f"{Colors.BOLD}Enter End Address: {Colors.ENDC}").strip()
    
    if not start_address or not end_address:
        print_error("Start and End addresses cannot be empty.")
        return

    # 3. Build the payload based on schemas.TripCreate [cite: schemas.py]
    payload = {
        "passenger_id": passenger_id,
        "driver_id": None,  # The service will find this
        "start_location_address": start_address,
        "end_location_address": end_address,
        "status": "requested"
    }
    
    try:
        print_info("Finding nearby drivers and creating your trip...")
        
        # 4. Call the Trip service endpoint [cite: trips.py]
        # Note: Your trips.py doesn't show auth, but we send it for good practice.
        response = requests.post(
            f"{TRIP_API_BASE_URL}/api/v1/trips/", 
            json=payload,
            headers={"Authorization": f"Bearer {id_token}"}
        )
        
        # 5. Handle the response
        if response.status_code == 201:  # 201 Created
            data = response.json()
            trip = data.get('trip')
            drivers = data.get('nearby_drivers')
            
            print_success("Trip Created Successfully!")
            print(f"  Trip ID: {trip.get('id')}")
            print(f"  Status: {trip.get('status')}")
            print(f"  From: {trip.get('start_location_address')}")
            print(f"  To: {trip.get('end_location_address')}")
            
            if drivers:
                print_info(f"\nFound {len(drivers)} nearby driver(s):")
                print("-" * 40)
                for driver in drivers:
                    # 'driver_id' is from DriverInfo model in main.py
                    # 'distance_km' is also from DriverInfo
                    print(f"  Driver ID: {driver.get('driver_id')}")
                    print(f"  Service: {driver.get('service_type')}")
                    print(f"  Location: ({driver.get('lat')}, {driver.get('lng')})")
                    print(f"  Distance: {driver.get('distance_km')} km away")
                    print("-" * 40)
            else:
                print_warning("Your trip was created, but no nearby drivers were found at this time.")

        # Handle specific errors from services.py
        elif response.status_code == 404:
            print_error(f"No nearby drivers were found. Please try again later.")
            print_error(f"Details: {response.json().get('detail')}")
        elif response.status_code == 503 or response.status_code == 502:
            print_error(f"A required service (Driver or Passenger location) is unavailable.")
            print_error(f"Details: {response.json().get('detail')}")
        else:
            print_error(f"Failed to create trip: {response.status_code} - {response.text}")

    except requests.exceptions.RequestException as e:
        print_error(f"Connection error. Is the Trip service running on port 8001?")
        print_error(f"Details: {e}")
    except Exception as e:
        print_error(f"An unexpected error occurred: {e}")

def main_menu():
    """Display main menu and handle user input"""
    
    # Validate Firebase API Key
    if not FIREBASE_API_KEY:
        print_error("FIREBASE_API_KEY not found in .env file!")
        print_info("Please add your Firebase API Key to the .env file")
        return
    
    while True:
        print_header("DEVELOPMENT CLIENT")
        
        if current_user:
            print(f"{Colors.OKGREEN}● Logged in as: {current_user.get('email', 'Unknown')}{Colors.ENDC}\n")
        else:
            print(f"{Colors.WARNING}● Not logged in{Colors.ENDC}\n")
        
        print("1. Sign Up")
        print("2. Sign In")
        print("3. Sign Out")
        print("4. Show Current User")
        print("5. Refresh Token")
        print("6. Get All Users")
        print("7. Get User by ID")
        print("8. Update User")
        print("9. Get My Profile")  # <-- NEW
        print("10. Create Driver Profile")  # <-- UPDATED NUMBER
        print("11. Update location")
        print("12. Set Driver Status (Online/Offline)")  # <-- ADD THIS
        print("13. Request a Trip")
        print("0. Exit")
        
        choice = input(f"\n{Colors.BOLD}Enter your choice: {Colors.ENDC}").strip()
        
        if choice == "1":
            sign_up()
        elif choice == "2":
            sign_in()
        elif choice == "3":
            sign_out()
        elif choice == "4":
            show_current_user()
        elif choice == "5":
            refresh_id_token()
        elif choice == "6":
            get_all_users()
        elif choice == "7":
            get_user_by_id()
        elif choice == "8":
            update_user()
        elif choice == "9":
            get_my_profile()
        elif choice == "10":
            create_driver_profile()  
        elif choice == "11":
            update_location()
        elif choice == "12":  
            update_driver_status()
        elif choice == "13":  # <-- ADD THIS
            request_a_trip()
        elif choice == "0":
            print_success("Goodbye!")
            break
        else:
            print_error("Invalid choice!")
        
        input(f"\n{Colors.OKCYAN}Press Enter to continue...{Colors.ENDC}")



if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Program interrupted by user{Colors.ENDC}")
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")