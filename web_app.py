from flask import Flask, render_template, request
from research_agent_full import run_research_agent  # reuse our backend function
from dotenv import load_dotenv
import os

# Load environment variables from .env
load_dotenv()

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        company = request.form.get("company")
        role = request.form.get("role")

        if not company or not role:
            return render_template("index.html", error="Please enter both fields.")

        # Run the research agent and get the results
        data = run_research_agent(company, role)

        # Pass results to the result template
        return render_template("result.html", data=data)

    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
