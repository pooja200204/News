from flask import Flask, render_template, request
import requests
import feedparser
from datetime import datetime, timedelta
from dateutil import parser as dateparser
import pandas as pd
import plotly.express as px
import io, base64

app = Flask(__name__)

# -------------------------
# Configuration
# -------------------------
FNO_STOCKS = [
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK",
    "SBIN", "AXISBANK", "LT", "ONGC", "ITC"
]

TIME_RANGES = {
    "1 Week": 7,
    "1 Month": 30,
    "3 Months": 90,
    "6 Months": 180,
    "1 Year": 365
}

# -------------------------
# News Fetcher (Google News RSS)
# -------------------------
def fetch_google_news(query, max_items=20):
    url = f"https://news.google.com/rss/search?q={requests.utils.quote(query)}&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(url)
    articles = []
    for entry in feed.entries[:max_items]:
        try:
            pub_date = dateparser.parse(entry.published)
        except Exception:
            pub_date = None
        articles.append({
            "title": entry.title,
            "summary": entry.get("summary", ""),
            "link": entry.link,
            "published": pub_date,
            "source": entry.get("source", {}).get("title", "Google News")
        })
    return articles

# -------------------------
# Filter by date range
# -------------------------
def filter_articles(articles, days):
    if not days:
        return articles
    cutoff = datetime.now() - timedelta(days=days)
    return [a for a in articles if a["published"] and a["published"] >= cutoff]

# -------------------------
# Convert to dataframe
# -------------------------
def articles_to_df(articles):
    if not articles:
        return pd.DataFrame()
    df = pd.DataFrame(articles)
    df["published"] = pd.to_datetime(df["published"])
    df = df.sort_values("published", ascending=False)
    return df

# -------------------------
# Visualization (Plotly)
# -------------------------
def generate_plot(df):
    if df.empty:
        return None
    df["date"] = df["published"].dt.date
    count_df = df.groupby("date").size().reset_index(name="Articles")
    fig = px.line(count_df, x="date", y="Articles", title="News Trend Over Time", markers=True)
    buf = io.BytesIO()
    fig.write_html(buf, include_plotlyjs="cdn")
    html_str = buf.getvalue().decode()
    return html_str

# -------------------------
# Flask Routes
# -------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    selected_stock = "RELIANCE"
    selected_range = "1 Month"
    results = []
    plot_html = None

    if request.method == "POST":
        selected_stock = request.form.get("stock")
        selected_range = request.form.get("range")

        # Fetch data from Google News
        articles = fetch_google_news(f"{selected_stock} Bloomberg OR Yahoo Finance")
        filtered = filter_articles(articles, TIME_RANGES[selected_range])

        # Convert to DataFrame
        df = articles_to_df(filtered)

        # Generate Plotly chart
        plot_html = generate_plot(df)

        # Convert datetime to readable
        for r in filtered:
            if r["published"]:
                r["published"] = r["published"].strftime("%Y-%m-%d %H:%M")

        results = filtered

    return render_template(
        "index.html",
        stocks=FNO_STOCKS,
        ranges=TIME_RANGES.keys(),
        selected_stock=selected_stock,
        selected_range=selected_range,
        results=results,
        plot_html=plot_html
    )

# -------------------------
# Main entry
# -------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
