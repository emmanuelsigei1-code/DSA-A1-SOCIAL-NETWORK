import unittest
from system.friend_manager import FriendManager
from system.recommendation_engine import recommend_friends
from collections import deque


class TestFriendManager(unittest.TestCase):
    """Test suite for FriendManager class"""

    def setUp(self):
        """Set up test fixtures before each test"""
        self.fm = FriendManager()

    def test_create_user_success(self):
        """Test successful user creation"""
        result = self.fm.create_user("testuser1", "password123")
        self.assertTrue(result)
        self.assertIn("testuser1", self.fm.network)

    def test_create_user_duplicate(self):
        """Test that duplicate users cannot be created"""
        self.fm.create_user("testuser2", "password123")
        result = self.fm.create_user("testuser2", "password456")
        self.assertFalse(result)

    def test_login_success(self):
        """Test successful login"""
        self.fm.create_user("testuser3", "password123")
        result = self.fm.login("testuser3", "password123")
        self.assertTrue(result)

    def test_login_failure_wrong_password(self):
        """Test login fails with wrong password"""
        self.fm.create_user("testuser4", "password123")
        result = self.fm.login("testuser4", "wrongpassword")
        self.assertFalse(result)

    def test_login_failure_nonexistent_user(self):
        """Test login fails for non-existent user"""
        result = self.fm.login("nonexistent", "password123")
        self.assertFalse(result)

    def test_accept_request_creates_friendship(self):
        """Test that accepting request creates friendship"""
        self.fm.create_user("user1", "pass")
        self.fm.create_user("user2", "pass")
        
        self.fm.accept_request("user1", "user2")
        
        self.assertIn("user2", self.fm.network["user1"])
        self.assertIn("user1", self.fm.network["user2"])

    def test_undo_removes_friendship(self):
        """Test that undo removes the last friendship"""
        self.fm.create_user("user3", "pass")
        self.fm.create_user("user4", "pass")
        
        self.fm.accept_request("user3", "user4")
        self.assertIn("user4", self.fm.network["user3"])
        
        self.fm.undo()
        self.assertNotIn("user4", self.fm.network["user3"])

    def test_delete_user_removes_all_friendships(self):
        """Test that deleting user removes all friendships"""
        self.fm.create_user("user5", "pass")
        self.fm.create_user("user6", "pass")
        self.fm.accept_request("user5", "user6")
        
        self.fm.delete_user("user5")
        
        self.assertNotIn("user5", self.fm.network)
        self.assertNotIn("user5", self.fm.network["user6"])

    def test_get_mutual_friends(self):
        """Test mutual friends calculation"""
        self.fm.create_user("userA", "pass")
        self.fm.create_user("userB", "pass")
        self.fm.create_user("userC", "pass")
        
        self.fm.accept_request("userA", "userC")
        self.fm.accept_request("userB", "userC")
        
        mutual = self.fm.get_mutual_friends("userA", "userB")
        self.assertIn("userC", mutual)
        self.assertEqual(len(mutual), 1)

    def test_search_users_by_username(self):
        """Test user search functionality"""
        self.fm.create_user("alice", "pass")
        self.fm.create_user("bob", "pass")
        self.fm.create_user("alex", "pass")
        
        results = self.fm.search_users("al")
        self.assertIn("alice", results)
        self.assertIn("alex", results)
        self.assertNotIn("bob", results)

    def test_find_path_between_users(self):
        """Test shortest path finding between users"""
        # Create chain: A-B-C-D
        self.fm.create_user("A", "pass")
        self.fm.create_user("B", "pass")
        self.fm.create_user("C", "pass")
        self.fm.create_user("D", "pass")
        
        self.fm.accept_request("A", "B")
        self.fm.accept_request("B", "C")
        self.fm.accept_request("C", "D")
        
        path = self.fm.find_path("A", "D")
        self.assertEqual(len(path), 4)  # A-B-C-D
        self.assertEqual(path[0], "A")
        self.assertEqual(path[-1], "D")

    def test_find_path_no_connection(self):
        """Test path finding when users are not connected"""
        self.fm.create_user("X", "pass")
        self.fm.create_user("Y", "pass")
        
        path = self.fm.find_path("X", "Y")
        self.assertIsNone(path)

    def test_get_network_statistics(self):
        """Test network statistics calculation"""
        self.fm.create_user("stat1", "pass")
        self.fm.create_user("stat2", "pass")
        self.fm.create_user("stat3", "pass")
        
        self.fm.accept_request("stat1", "stat2")
        self.fm.accept_request("stat2", "stat3")
        
        stats = self.fm.get_network_statistics()
        
        self.assertIn("total_users", stats)
        self.assertIn("total_friendships", stats)
        self.assertIn("average_degree", stats)
        self.assertGreater(stats["total_users"], 0)

    def test_find_communities(self):
        """Test community detection algorithm"""
        # Create two separate communities
        # Community 1: A-B-C
        self.fm.create_user("comA", "pass")
        self.fm.create_user("comB", "pass")
        self.fm.create_user("comC", "pass")
        
        # Community 2: X-Y-Z
        self.fm.create_user("comX", "pass")
        self.fm.create_user("comY", "pass")
        self.fm.create_user("comZ", "pass")
        
        self.fm.accept_request("comA", "comB")
        self.fm.accept_request("comB", "comC")
        self.fm.accept_request("comA", "comC")
        
        self.fm.accept_request("comX", "comY")
        self.fm.accept_request("comY", "comZ")
        self.fm.accept_request("comX", "comZ")
        
        communities = self.fm.find_communities()
        self.assertGreater(len(communities), 0)

    def test_get_activity_history(self):
        """Test activity history tracking"""
        self.fm.create_user("hist1", "pass")
        self.fm.create_user("hist2", "pass")
        
        self.fm.accept_request("hist1", "hist2")
        
        history = self.fm.get_activity_history()
        self.assertGreater(len(history), 0)

    def test_activity_history_contains_actions(self):
        """Test that activity history records correct actions"""
        self.fm.create_user("act1", "pass")
        self.fm.create_user("act2", "pass")
        self.fm.create_user("act3", "pass")
        
        self.fm.accept_request("act1", "act2")
        self.fm.accept_request("act2", "act3")
        
        history = self.fm.get_activity_history()
        
        # Should have at least 2 friendship actions
        self.assertGreaterEqual(len(history), 2)


class TestRecommendationEngine(unittest.TestCase):
    """Test suite for recommendation engine"""

    def setUp(self):
        """Set up test fixtures"""
        self.fm = FriendManager()

    def test_recommend_friends_basic(self):
        """Test basic friend recommendation"""
        self.fm.create_user("rec1", "pass")
        self.fm.create_user("rec2", "pass")
        self.fm.create_user("rec3", "pass")
        
        self.fm.accept_request("rec1", "rec2")
        self.fm.accept_request("rec2", "rec3")
        
        recommendations = recommend_friends(self.fm.network, "rec1")
        self.assertIn("rec3", recommendations)

    def test_recommend_friends_empty_network(self):
        """Test recommendations for isolated user"""
        self.fm.create_user("isolated", "pass")
        
        recommendations = recommend_friends(self.fm.network, "isolated")
        self.assertEqual(len(recommendations), 0)

    def test_recommend_friends_nonexistent_user(self):
        """Test recommendations for non-existent user"""
        recommendations = recommend_friends(self.fm.network, "nonexistent")
        self.assertEqual(len(recommendations), [])


class TestNetworkStructures(unittest.TestCase):
    """Test suite for network data structures"""

    def test_network_is_undirected(self):
        """Test that network is undirected (symmetric)"""
        fm = FriendManager()
        fm.create_user("user_x", "pass")
        fm.create_user("user_y", "pass")
        
        fm.accept_request("user_x", "user_y")
        
        # Check symmetric relationship
        self.assertIn("user_y", fm.network["user_x"])
        self.assertIn("user_x", fm.network["user_y"])

    def test_network_no_self_loops(self):
        """Test that network has no self-loops"""
        fm = FriendManager()
        fm.create_user("loopuser", "pass")
        
        # No user should be in their own friend list
        self.assertNotIn("loopuser", fm.network["loopuser"])


if __name__ == "__main__":
    unittest.main()

