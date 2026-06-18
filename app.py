import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import random

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-in-prod')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///groupchatin.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    display_name = db.Column(db.String(120), nullable=False)
    title = db.Column(db.String(200), nullable=True)
    about = db.Column(db.Text, nullable=True)
    connections = db.Column(db.Integer, default=0)
    posts = db.relationship('Post', backref='author', lazy=True)
    endorsements_given = db.relationship('Endorsement', foreign_keys='Endorsement.giver_id', backref='giver', lazy=True)
    endorsements_received = db.relationship('Endorsement', foreign_keys='Endorsement.receiver_id', backref='receiver', lazy=True)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    likes = db.Column(db.Integer, default=0)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Endorsement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    skill = db.Column(db.String(200), nullable=False)
    giver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# Seed data
def seed_data():
    if User.query.first():
        return
    # Create users
    users_data = [
        {'username': 'alice', 'display_name': 'Alice Chen', 'title': 'Chief Meme Officer', 'about': 'Late-night discourse specialist. Meme curator. Sleep is for the weak.', 'connections': 42},
        {'username': 'bob', 'display_name': 'Bob Martinez', 'title': 'VP of Late Night Discourse', 'about': 'I turn every conversation into a debate about pizza toppings. 3am hot takes specialist.', 'connections': 38},
        {'username': 'charlie', 'display_name': 'Charlie Kim', 'title': 'Director of Group Chat Vibes', 'about': 'Keeping the energy positive since freshman year. Emoji consultant.', 'connections': 55},
        {'username': 'diana', 'display_name': 'Diana Patel', 'title': 'Head of Reaction GIF Procurement', 'about': 'If it\'s not a GIF, it didn\'t happen. GIPHY power user.', 'connections': 47},
    ]
    for u in users_data:
        user = User(**u)
        db.session.add(user)
    db.session.commit()

    # Create posts (iconic moments reframed as achievements)
    posts_data = [
        {'content': '🎉 Successfully orchestrated a 147-message thread debating whether a hot dog is a sandwich. 12 participants, 3 GIFs, 2 emoji wars. #Leadership #CulinaryEthics', 'author_id': 1},
        {'content': '📊 Published groundbreaking analysis: "The Correlation Between Late-Night Meme Sharing and Exam Performance" – findings inconclusive, but we had fun. #Research #MemeEconomy', 'author_id': 2},
        {'content': '🤝 Closed a major deal: Convinced the group to switch from Discord to Slack for exactly 48 hours before unanimously reverting. #ChangeManagement #Oops', 'author_id': 3},
        {'content': '🏆 Awarded "Most Likely to Send a Cat Video at 3 AM" for the third consecutive semester. Grateful for the recognition. #Hustle #CatVideos', 'author_id': 4},
        {'content': '🚀 Launched a new initiative: "Friday Night Roast" – weekly tradition of roasting each other\'s Spotify playlists. Engagement up 300%. #Culture #RoastMe', 'author_id': 1},
    ]
    for p in posts_data:
        post = Post(**p, timestamp=datetime.utcnow())
        db.session.add(post)
    db.session.commit()

    # Create endorsements
    endorsements_data = [
        {'skill': 'Can send memes at 3am', 'giver_id': 2, 'receiver_id': 1},
        {'skill': 'Emotional support via reaction GIFs', 'giver_id': 1, 'receiver_id': 3},
        {'skill': 'Debate champion (pizza toppings division)', 'giver_id': 3, 'receiver_id': 2},
        {'skill': 'Procurement of rare GIFs', 'giver_id': 2, 'receiver_id': 4},
        {'skill': 'Group chat morale boost', 'giver_id': 4, 'receiver_id': 3},
    ]
    for e in endorsements_data:
        endorsement = Endorsement(**e)
        db.session.add(endorsement)
    db.session.commit()

# Initialize DB and seed
with app.app_context():
    db.create_all()
    seed_data()

# Routes
@app.route('/')
def index():
    username = session.get('username')
    user = User.query.filter_by(username=username).first() if username else None
    posts = Post.query.order_by(Post.timestamp.desc()).all()
    return render_template('index.html', user=user, posts=posts)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if not username:
            flash('Username cannot be empty')
            return redirect(url_for('login'))
        # Find or create user
        user = User.query.filter_by(username=username).first()
        if not user:
            # Create new user with a default title
            user = User(
                username=username,
                display_name=username.capitalize(),
                title='Group Chat Enthusiast',
                about='Just joined the conversation.',
                connections=0
            )
            db.session.add(user)
            db.session.commit()
        session['username'] = user.username
        flash('Logged in successfully')
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Logged out')
    return redirect(url_for('index'))

@app.route('/profile/<username>')
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    endorsements = Endorsement.query.filter_by(receiver_id=user.id).all()
    posts = Post.query.filter_by(author_id=user.id).order_by(Post.timestamp.desc()).all()
    return render_template('profile.html', user=user, endorsements=endorsements, posts=posts)

@app.route('/post/new', methods=['POST'])
def new_post():
    username = session.get('username')
    if not username:
        flash('You must be logged in to post')
        return redirect(url_for('login'))
    user = User.query.filter_by(username=username).first()
    content = request.form.get('content', '').strip()
    if not content:
        flash('Post content cannot be empty')
        return redirect(url_for('index'))
    post = Post(content=content, author_id=user.id)
    db.session.add(post)
    db.session.commit()
    flash('Post published!')
    return redirect(url_for('index'))

@app.route('/post/<int:post_id>/like', methods=['POST'])
def like_post(post_id):
    post = Post.query.get_or_404(post_id)
    post.likes += 1
    db.session.commit()
    return redirect(request.referrer or url_for('index'))

@app.route('/endorse/<username>', methods=['POST'])
def endorse(username):
    giver_username = session.get('username')
    if not giver_username:
        flash('Login to endorse')
        return redirect(url_for('login'))
    giver = User.query.filter_by(username=giver_username).first()
    receiver = User.query.filter_by(username=username).first_or_404()
    if giver == receiver:
        flash('You cannot endorse yourself')
        return redirect(url_for('profile', username=username))
    skill = request.form.get('skill', '').strip()
    if not skill:
        flash('Please enter a skill to endorse')
        return redirect(url_for('profile', username=username))
    # Check if already endorsed this skill for this user
    existing = Endorsement.query.filter_by(giver_id=giver.id, receiver_id=receiver.id, skill=skill).first()
    if existing:
        flash('You already endorsed this skill for this user')
        return redirect(url_for('profile', username=username))
    endorsement = Endorsement(skill=skill, giver_id=giver.id, receiver_id=receiver.id)
    db.session.add(endorsement)
    # Increase connections count as a fun metric
    receiver.connections += 1
    db.session.commit()
    flash(f'Endorsed {receiver.display_name} for "{skill}"!')
    return redirect(url_for('profile', username=username))

if __name__ == '__main__':
    app.run(debug=True)
# trying
# adjust
# good enough
# good enough
