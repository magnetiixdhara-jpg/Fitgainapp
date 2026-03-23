#!/usr/bin/env python3

import requests
import sys
import json
import time
from datetime import datetime

class FitnessTrackerAPITester:
    def __init__(self, base_url="https://fitgain-ai-coach.preview.emergentagent.com"):
        self.base_url = base_url
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def log_result(self, test_name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {test_name} - PASSED")
        else:
            print(f"❌ {test_name} - FAILED: {details}")
            self.failed_tests.append({"test": test_name, "error": details})

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.session_token:
            test_headers['Authorization'] = f'Bearer {self.session_token}'
        
        if headers:
            test_headers.update(headers)

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=30)

            success = response.status_code == expected_status
            
            if success:
                self.log_result(name, True)
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_detail = response.json()
                    error_msg += f" - {error_detail}"
                except:
                    error_msg += f" - {response.text[:200]}"
                
                self.log_result(name, False, error_msg)
                return False, {}

        except Exception as e:
            self.log_result(name, False, f"Request failed: {str(e)}")
            return False, {}

    def setup_test_user(self):
        """Create test user and session in MongoDB"""
        print("\n🔧 Setting up test user...")
        
        # Create test user via MongoDB
        import subprocess
        
        timestamp = int(time.time())
        user_id = f"test-user-{timestamp}"
        session_token = f"test_session_{timestamp}"
        
        mongo_script = f"""
        use('test_database');
        var userId = '{user_id}';
        var sessionToken = '{session_token}';
        db.users.insertOne({{
          user_id: userId,
          email: 'test.user.{timestamp}@example.com',
          name: 'Test User',
          picture: 'https://via.placeholder.com/150',
          created_at: new Date()
        }});
        db.user_sessions.insertOne({{
          user_id: userId,
          session_token: sessionToken,
          expires_at: new Date(Date.now() + 7*24*60*60*1000),
          created_at: new Date()
        }});
        print('Setup complete');
        """
        
        try:
            result = subprocess.run(
                ['mongosh', '--eval', mongo_script],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode == 0:
                self.session_token = session_token
                self.user_id = user_id
                print(f"✅ Test user created: {user_id}")
                print(f"✅ Session token: {session_token}")
                return True
            else:
                print(f"❌ MongoDB setup failed: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"❌ MongoDB setup error: {e}")
            return False

    def test_auth_endpoints(self):
        """Test authentication endpoints"""
        print("\n📋 Testing Authentication Endpoints...")
        
        # Test /auth/me
        success, user_data = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        
        if success and user_data:
            print(f"   User: {user_data.get('name')} ({user_data.get('email')})")

    def test_profile_endpoints(self):
        """Test profile management"""
        print("\n📋 Testing Profile Endpoints...")
        
        # Test create profile
        profile_data = {
            "goal": "weight_gain",
            "current_weight": 70.5,
            "target_weight": 80.0,
            "height": 175.0,
            "age": 25,
            "gender": "male"
        }
        
        success, created_profile = self.run_test(
            "Create Profile",
            "POST",
            "profile",
            200,
            data=profile_data
        )
        
        # Test get profile
        self.run_test(
            "Get Profile",
            "GET",
            "profile",
            200
        )
        
        # Test update profile
        update_data = {
            "current_weight": 71.0,
            "privacy_mode": True
        }
        
        self.run_test(
            "Update Profile",
            "PUT",
            "profile",
            200,
            data=update_data
        )

    def test_workout_endpoints(self):
        """Test workout logging"""
        print("\n📋 Testing Workout Endpoints...")
        
        # Test log workout
        workout_data = {
            "exercise_name": "Bench Press",
            "muscle_group": "Chest",
            "sets": 3,
            "reps": 10,
            "weight": 80.0,
            "notes": "Good form, felt strong"
        }
        
        success, workout_log = self.run_test(
            "Log Workout",
            "POST",
            "workouts",
            200,
            data=workout_data
        )
        
        # Test get workouts
        self.run_test(
            "Get Workouts",
            "GET",
            "workouts?limit=10",
            200
        )

    def test_calorie_endpoints(self):
        """Test calorie tracking"""
        print("\n📋 Testing Calorie Endpoints...")
        
        # Test log calories
        calorie_data = {
            "meal_name": "Protein Shake",
            "calories": 300,
            "protein": 25,
            "carbs": 10,
            "fats": 5
        }
        
        success, calorie_log = self.run_test(
            "Log Calories",
            "POST",
            "calories",
            200,
            data=calorie_data
        )
        
        # Test get calories
        self.run_test(
            "Get Calories",
            "GET",
            "calories?days=7",
            200
        )

    def test_exercise_endpoints(self):
        """Test exercise library"""
        print("\n📋 Testing Exercise Endpoints...")
        
        # Test get all exercises
        success, exercises = self.run_test(
            "Get All Exercises",
            "GET",
            "exercises",
            200
        )
        
        if success and exercises:
            print(f"   Found {len(exercises)} exercises")
        
        # Test get exercises by goal
        self.run_test(
            "Get Exercises by Goal",
            "GET",
            "exercises?goal=weight_gain",
            200
        )

    def test_ai_chat_endpoint(self):
        """Test AI chat functionality"""
        print("\n📋 Testing AI Chat Endpoint...")
        
        chat_data = {
            "message": "What's the best form for bench press?"
        }
        
        print("   Note: AI response may take 5-10 seconds...")
        success, response = self.run_test(
            "AI Chat",
            "POST",
            "ai/chat",
            200,
            data=chat_data
        )
        
        if success and response:
            ai_response = response.get('response', '')
            print(f"   AI Response: {ai_response[:100]}...")

    def test_photo_endpoints(self):
        """Test progress photo upload (basic endpoint test)"""
        print("\n📋 Testing Photo Endpoints...")
        
        # Test get photos (should return empty list initially)
        self.run_test(
            "Get Progress Photos",
            "GET",
            "photos",
            200
        )
        
        # Note: File upload testing would require multipart/form-data
        # which is more complex to test in this simple script

    def cleanup_test_data(self):
        """Clean up test data"""
        print("\n🧹 Cleaning up test data...")
        
        if not self.user_id:
            return
            
        import subprocess
        
        cleanup_script = f"""
        use('test_database');
        db.users.deleteMany({{user_id: '{self.user_id}'}});
        db.user_sessions.deleteMany({{user_id: '{self.user_id}'}});
        db.user_profiles.deleteMany({{user_id: '{self.user_id}'}});
        db.workout_logs.deleteMany({{user_id: '{self.user_id}'}});
        db.calorie_logs.deleteMany({{user_id: '{self.user_id}'}});
        db.progress_photos.deleteMany({{user_id: '{self.user_id}'}});
        db.chat_messages.deleteMany({{user_id: '{self.user_id}'}});
        print('Cleanup complete');
        """
        
        try:
            subprocess.run(['mongosh', '--eval', cleanup_script], timeout=30)
            print("✅ Test data cleaned up")
        except Exception as e:
            print(f"⚠️  Cleanup warning: {e}")

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Fitness Tracker API Tests")
        print(f"🎯 Target: {self.base_url}")
        print("=" * 60)
        
        # Setup
        if not self.setup_test_user():
            print("❌ Failed to setup test user. Aborting tests.")
            return False
        
        try:
            # Run all test suites
            self.test_auth_endpoints()
            self.test_profile_endpoints()
            self.test_workout_endpoints()
            self.test_calorie_endpoints()
            self.test_exercise_endpoints()
            self.test_ai_chat_endpoint()
            self.test_photo_endpoints()
            
        finally:
            # Always cleanup
            self.cleanup_test_data()
        
        # Print summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {len(self.failed_tests)}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        if self.failed_tests:
            print("\n❌ FAILED TESTS:")
            for failure in self.failed_tests:
                print(f"   • {failure['test']}: {failure['error']}")
        
        return len(self.failed_tests) == 0

def main():
    tester = FitnessTrackerAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())