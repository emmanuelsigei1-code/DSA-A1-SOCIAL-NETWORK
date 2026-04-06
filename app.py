from flask import Flask, render_template, request, redirect, url_for, session, flash
from system.friend_manager import FriendManager
from system.recommendation_engine import recommend_friends

app = Flask(__name__)
app.secret_key = "replace-this-with-a-secure-key"
fm = FriendManager()


def get_current_user():
    return session.get("username")


@app.route("/")
def index():
    if not get_current_user():
        return redirect(url_for("login"))
    return redirect(url_for("network"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("network"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        canonical_username = fm.login(username, password)
        if canonical_username:
            session["username"] = canonical_username
            flash("Login successful.", "success")
            return redirect(url_for("network"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("network"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Username and password are required.", "danger")
        elif fm.create_user(username, password):
            flash("Registration complete. Please log in.", "success")
            return redirect(url_for("login"))
        else:
            flash("Username already exists.", "danger")

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.pop("username", None)
    flash("Logged out.", "info")
    return redirect(url_for("login"))


@app.route("/network")
def network():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    return render_template(
        "network.html",
        user=user,
        network=fm.network,
    )


@app.route("/feed", methods=["GET", "POST"])
def feed():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    if request.method == "POST":
        caption = request.form.get("caption", "").strip()
        image_url = request.form.get("image_url", "").strip()

        if not caption and not image_url:
            flash("Post caption or image URL is required.", "danger")
        else:
            fm.create_post(user, caption, image_url)
            flash("Your post is live.", "success")
            return redirect(url_for("feed"))

    posts = fm.get_feed(user)
    return render_template("feed.html", user=user, posts=posts)


@app.route("/post/<int:post_id>/like", methods=["POST"])
def like_post(post_id):
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    fm.toggle_like(post_id, user)
    return redirect(request.referrer or url_for("feed"))


@app.route("/follow/<username>", methods=["POST"])
def follow_user(username):
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    if username == user:
        flash("You cannot follow yourself.", "danger")
    elif username not in fm.network:
        flash("User not found.", "danger")
    else:
        fm.follow_user(user, username)
        flash(f"You are now following {username}.", "success")

    return redirect(url_for("profile", username=username))


@app.route("/unfollow/<username>", methods=["POST"])
def unfollow_user(username):
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    if username == user:
        flash("You cannot unfollow yourself.", "danger")
    elif username not in fm.network:
        flash("User not found.", "danger")
    else:
        fm.unfollow_user(user, username)
        flash(f"You have unfollowed {username}.", "info")

    return redirect(url_for("profile", username=username))


@app.route("/send-request", methods=["POST"])
def send_request():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    receiver = request.form.get("receiver", "").strip()
    if not receiver:
        flash("Receiver username is required.", "danger")
    elif receiver == user:
        flash("You cannot send a request to yourself.", "danger")
    elif receiver not in fm.network:
        flash("Receiver does not exist.", "danger")
    else:
        fm.send_request(user, receiver)
        flash(f"Friend request sent to {receiver}.", "success")

    return redirect(url_for("network"))


@app.route("/accept-request", methods=["POST"])
def accept_request():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    sender = request.form.get("sender", "").strip()
    if not sender:
        flash("Sender username is required.", "danger")
    elif sender not in fm.network:
        flash("Sender does not exist.", "danger")
    elif sender == user:
        flash("Invalid sender.", "danger")
    else:
        fm.accept_request(sender, user)
        flash(f"Friend request accepted from {sender}.", "success")

    return redirect(url_for("network"))


@app.route("/recommendations")
def recommendations():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    recs = recommend_friends(fm.network, user)
    return render_template("recommendations.html", user=user, recommendations=recs)


@app.route("/undo", methods=["POST"])
def undo():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    fm.undo()
    flash("Undo completed.", "info")
    return redirect(url_for("network"))


@app.route("/delete-user", methods=["POST"])
def delete_user():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    username = request.form.get("username", "").strip()
    if not username:
        flash("Username is required.", "danger")
    elif username not in fm.network:
        flash("User does not exist.", "danger")
    else:
        fm.delete_user(username)
        flash(f"User {username} deleted.", "success")
        if username == user:
            session.pop("username", None)
            return redirect(url_for("login"))

    return redirect(url_for("network"))


# ✅ NEW ROUTES FOR NEW FEATURES

@app.route("/search", methods=["GET", "POST"])
def search():
    """Search for users by username"""
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    
    search_results = []
    search_query = ""
    
    if request.method == "POST":
        search_query = request.form.get("query", "").strip()
        if search_query:
            search_results = fm.search_users(search_query)
    
    return render_template(
        "search.html",
        user=user,
        search_query=search_query,
        results=search_results
    )


@app.route("/profile/<username>")
def profile(username):
    """View user profile"""
    current_user = get_current_user()
    if not current_user:
        return redirect(url_for("login"))
    
    profile_data = fm.get_user_profile(username)
    if not profile_data:
        flash("User not found.", "danger")
        return redirect(url_for("network"))
    
    mutual_count = fm.get_mutual_friends_count(current_user, username)
    is_following = fm.is_following(current_user, username) if current_user != username else False
    posts = fm.get_user_posts(username)
    
    return render_template(
        "profile.html",
        user=current_user,
        profile_user=profile_data,
        mutual_friends_count=mutual_count,
        is_following=is_following,
        posts=posts
    )


@app.route("/profile/edit", methods=["GET", "POST"])
def edit_profile():
    """Edit current user's profile"""
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    
    if request.method == "POST":
        bio = request.form.get("bio", "").strip()
        interests = request.form.get("interests", "").strip()
        location = request.form.get("location", "").strip()
        profile_picture = request.form.get("profile_picture", "").strip()
        
        fm.update_user_profile(user, bio, interests, location, profile_picture)
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile", username=user))
    
    profile_data = fm.get_user_profile(user)
    return render_template("edit_profile.html", user=user, profile_data=profile_data)


@app.route("/network-stats")
def network_stats():
    """View network statistics"""
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    
    stats = fm.get_network_statistics()
    communities = fm.find_communities()
    top_users = fm.get_most_connected_users(top_k=10)
    
    return render_template(
        "network_stats.html",
        user=user,
        stats=stats,
        communities=communities,
        top_users=top_users
    )


@app.route("/mutual-friends/<other_user>")
def mutual_friends(other_user):
    """View mutual friends with another user"""
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    
    if other_user not in fm.network:
        flash("User not found.", "danger")
        return redirect(url_for("network"))
    
    mutual = fm.get_mutual_friends(user, other_user)
    
    return render_template(
        "mutual_friends.html",
        user=user,
        other_user=other_user,
        mutual_friends=mutual,
        mutual_count=len(mutual)
    )


@app.route("/find-path/<target_user>")
def find_path(target_user):
    """Find the shortest path between current user and another user"""
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    
    if target_user not in fm.network:
        flash("User not found.", "danger")
        return redirect(url_for("network"))
    
    path = fm.find_path(user, target_user)
    path_length = len(path) - 1 if path else None  # Number of hops
    
    return render_template(
        "path_finder.html",
        user=user,
        target_user=target_user,
        path=path,
        path_length=path_length
    )


@app.route("/activity-log")
def activity_log():
    """View activity history"""
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    
    history = fm.get_activity_history()
    
    return render_template(
        "activity_log.html",
        user=user,
        activity_history=history
    )


@app.route("/users-by-interests/<interests_query>")
def users_by_interests(interests_query):
    """Find users by shared interests"""
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    
    results = fm.get_users_by_interests(interests_query)
    
    return render_template(
        "users_by_interests.html",
        user=user,
        interests_query=interests_query,
        results=results
    )


if __name__ == "__main__":
    app.run(debug=True)
