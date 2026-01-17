from flask import Flask, request, render_template, redirect, url_for, flash, session
import pandas as pd
import random
from flask_sqlalchemy import SQLAlchemy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)
app.secret_key = "secret123"
app.config['SQLALCHEMY_DATABASE_URI'] = "postgresql://postgres:abhi0548@localhost:5432/ecom_db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

with app.app_context():
    db.create_all()

trending_products = pd.read_csv("models/trending_products.csv")
train_data = pd.read_csv("models/clean_data.csv")

def truncate(text, length):
    return text[:length] + "..." if len(text) > length else text

def content_based_recommendations(data, item_name, top_n=5):
    item_name = item_name.lower()
    matches = data[data['Name'].str.lower().str.contains(item_name, na=False)]
    if matches.empty:
        return pd.DataFrame()
    selected_product = matches.iloc[0]['Name']
    tfidf = TfidfVectorizer(stop_words='english')
    tfidf_matrix = tfidf.fit_transform(data['Tags'])
    similarity = cosine_similarity(tfidf_matrix, tfidf_matrix)
    index = data[data['Name'] == selected_product].index[0]
    scores = list(enumerate(similarity[index]))
    scores = sorted(scores, key=lambda x: x[1], reverse=True)
    top_items = scores[1:top_n+1]
    indices = [i[0] for i in top_items]
    result = data.iloc[indices][['Name', 'Brand', 'ReviewCount', 'Rating', 'ImageURL']].copy()
    result['ImageURL'] = result['ImageURL'].fillna('/static/img/no_image.png')
    return result


@app.route("/")
@app.route("/index")
def index():
    images = [random.choice(random_image_urls) for _ in range(len(trending_products))]
    return render_template(
        "index.html",
        trending_products=trending_products.head(8),
        truncate=truncate,
        random_product_image_urls=images,
        random_price=random.choice(prices),
        user=session.get("user")
    )

@app.route("/main")
def main():
    return render_template("main.html")

@app.route("/signup", methods=["POST"])
def signup():
    username = request.form["username"]
    password = request.form["password"]

    if User.query.filter_by(username=username).first():
        flash("User already exists")
        return redirect(url_for("index"))

    db.session.add(User(username=username, password=password))
    db.session.commit()
    flash("Signup successful")
    return redirect(url_for("index"))

@app.route("/signin", methods=["POST"])
def signin():
    username = request.form["username"]
    password = request.form["password"]

    user = User.query.filter_by(username=username, password=password).first()
    if user:
        session["user"] = username
        return redirect(url_for("index"))

    flash("Invalid credentials")
    return redirect(url_for("index"))

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("index"))

@app.route("/recommendations", methods=["POST"])
def recommendations():
    prod = request.form.get("prod")
    nbr = int(request.form.get("nbr"))

    recs = content_based_recommendations(train_data, prod, nbr)

    if recs.empty:
        return render_template("main.html", message="No recommendations found.")

    return render_template(
        "main.html",
        content_based_rec=recs,
        truncate=truncate,
        random_price=random.choice(prices)
    )

random_image_urls = [
    "static/img/img_1.png",
    "static/img/img_2.png",
    "static/img/img_3.png",
    "static/img/img_4.png",
    "static/img/img_5.png",
    "static/img/img_6.png",
    "static/img/img_7.png",
    "static/img/img_8.png",
]

prices = [40, 50, 60, 70, 100, 120]

if __name__ == "__main__":
    app.run(debug=True)
