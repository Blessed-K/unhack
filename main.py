from fastapi import FastAPI
from recommender import rule_based_recommender

app = FastAPI()

@app.get("/recommend/{town}")
def recommend_crops(town: str):
    try:
        results = rule_based_recommender(town)
        return {"town": town, "recommendations": results}
    except Exception as e:
        return {"error": str(e)}
