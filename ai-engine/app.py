"""Flask API wrapper for the scheduling engine."""

from flask import Flask, request, jsonify
from scheduling.clustering import VenueClusterer, Venue
from scheduling.genetic import ScheduleOptimiser, StaffMember, Session, DayOfWeek
from scheduling.pricing import DynamicPricingEngine, PricingInput
from datetime import datetime

app = Flask(__name__)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "smartbook-ai-engine"})


@app.route("/api/cluster-venues", methods=["POST"])
def cluster_venues():
    data = request.get_json()

    venues = [
        Venue(
            id=v["id"], name=v["name"],
            latitude=v["latitude"], longitude=v["longitude"],
            capacity=v["capacity"],
            has_outdoor_space=v.get("has_outdoor_space", False),
            has_swimming_pool=v.get("has_swimming_pool", False),
        )
        for v in data["venues"]
    ]

    n_clusters = data.get("n_clusters", 3)
    clusterer = VenueClusterer(n_clusters=n_clusters)
    clusters = clusterer.fit(venues, auto_k=data.get("auto_k", False))

    return jsonify({
        "clusters": [c.summary() for c in clusters],
        "total_venues": len(venues),
        "num_clusters": len(clusters),
    })


@app.route("/api/generate-schedule", methods=["POST"])
def generate_schedule():
    data = request.get_json()

    staff = [
        StaffMember(
            id=s["id"], name=s["name"],
            qualifications=s.get("qualifications", []),
            dbs_cleared=s.get("dbs_cleared", True),
            available_days=[DayOfWeek(d) for d in s.get("available_days", [0,1,2,3,4])],
            max_sessions_per_day=s.get("max_sessions_per_day", 3),
            hourly_rate=s.get("hourly_rate", 12.50),
        )
        for s in data["staff"]
    ]

    sessions = [
        Session(
            id=s["id"], name=s["name"],
            venue_cluster_id=s.get("venue_cluster_id", 0),
            day=DayOfWeek(s["day"]),
            start_hour=s["start_hour"],
            duration_hours=s["duration_hours"],
            min_staff=s["min_staff"],
            max_children=s.get("max_children", 20),
            required_qualifications=s.get("required_qualifications", []),
            age_group=s.get("age_group", "5-11"),
        )
        for s in data["sessions"]
    ]

    cfg = data.get("config", {})
    optimiser = ScheduleOptimiser(
        staff=staff, sessions=sessions,
        population_size=cfg.get("population_size", 100),
        mutation_rate=cfg.get("mutation_rate", 0.15),
        crossover_rate=cfg.get("crossover_rate", 0.8),
    )

    progress = []
    def on_gen(gen, fitness):
        if gen % 20 == 0:
            progress.append({"generation": gen, "best_fitness": round(fitness, 2)})

    best = optimiser.run(generations=cfg.get("generations", 200), on_generation=on_gen)
    result = optimiser.format_schedule(best)
    result["evolution_progress"] = progress

    return jsonify(result)


@app.route("/api/calculate-price", methods=["POST"])
def calculate_price():
    data = request.get_json()

    inp = PricingInput(
        session_date=datetime.fromisoformat(data["session_date"]),
        current_bookings=data["current_bookings"],
        max_capacity=data["max_capacity"],
        is_peak_period=data.get("is_peak_period", False),
        booking_date=(
            datetime.fromisoformat(data["booking_date"])
            if data.get("booking_date") else datetime.now()
        ),
    )

    engine = DynamicPricingEngine()
    result = engine.calculate_price(inp)
    return jsonify(result.to_dict())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)