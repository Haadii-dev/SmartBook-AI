import pytest
from datetime import datetime
from scheduling.clustering import VenueClusterer, Venue
from scheduling.genetic import ScheduleOptimiser, StaffMember, Session, DayOfWeek, Schedule, Assignment
from scheduling.pricing import DynamicPricingEngine, PricingConfig, PricingInput


# --- venue clustering ---

class TestVenueClustering:

    def _sample_venues(self):
        return [
            Venue(id="v1", name="North Park", latitude=53.48, longitude=-2.24, capacity=30),
            Venue(id="v2", name="North Hall", latitude=53.47, longitude=-2.23, capacity=25),
            Venue(id="v3", name="South Centre", latitude=53.38, longitude=-2.20, capacity=20),
            Venue(id="v4", name="South Hall", latitude=53.37, longitude=-2.21, capacity=35),
            Venue(id="v5", name="East Pavilion", latitude=53.42, longitude=-2.10, capacity=15),
            Venue(id="v6", name="East Sports", latitude=53.43, longitude=-2.11, capacity=40),
        ]

    def test_clusters_created(self):
        venues = self._sample_venues()
        clusters = VenueClusterer(n_clusters=3).fit(venues)

        assert len(clusters) == 3
        all_ids = set()
        for c in clusters:
            all_ids.update(c.venue_ids)
        assert all_ids == {v.id for v in venues}

    def test_nearby_venues_cluster_together(self):
        venues = self._sample_venues()
        clusters = VenueClusterer(n_clusters=3).fit(venues)

        # north park and north hall should be in the same cluster
        for c in clusters:
            if "v1" in c.venue_ids:
                assert "v2" in c.venue_ids
                break

    def test_empty_list(self):
        assert VenueClusterer(n_clusters=3).fit([]) == []

    def test_single_venue(self):
        v = Venue(id="v1", name="Solo", latitude=53.48, longitude=-2.24, capacity=30)
        clusters = VenueClusterer(n_clusters=3).fit([v])
        assert len(clusters) == 1
        assert clusters[0].venues[0].id == "v1"

    def test_summary_format(self):
        clusters = VenueClusterer(n_clusters=2).fit(self._sample_venues())
        s = clusters[0].summary()
        assert "cluster_id" in s
        assert "num_venues" in s
        assert "centroid" in s
        assert "total_capacity" in s


# --- genetic algorithm ---

class TestScheduleOptimiser:

    def _make_data(self):
        staff = [
            StaffMember(id="s1", name="Alice", qualifications=["first_aid"], dbs_cleared=True, hourly_rate=12.50),
            StaffMember(id="s2", name="Bob", qualifications=["swimming_instructor", "first_aid"], dbs_cleared=True, hourly_rate=14.00),
            StaffMember(id="s3", name="Charlie", qualifications=["first_aid"], dbs_cleared=True, hourly_rate=11.00),
            StaffMember(id="s4", name="Diana", qualifications=["arts_crafts"], dbs_cleared=True, hourly_rate=12.00),
            StaffMember(id="s5", name="Eve", qualifications=["sports", "first_aid"], dbs_cleared=False, hourly_rate=13.00),
        ]
        sessions = [
            Session(id="sess1", name="Morning Sports", venue_cluster_id=0, day=DayOfWeek.MONDAY, start_hour=9, duration_hours=3, min_staff=2, max_children=20, required_qualifications=["first_aid"]),
            Session(id="sess2", name="Afternoon Arts", venue_cluster_id=0, day=DayOfWeek.MONDAY, start_hour=13, duration_hours=3, min_staff=1, max_children=15, required_qualifications=["arts_crafts"]),
            Session(id="sess3", name="Tuesday Swimming", venue_cluster_id=1, day=DayOfWeek.TUESDAY, start_hour=10, duration_hours=2, min_staff=2, max_children=12, required_qualifications=["swimming_instructor", "first_aid"]),
        ]
        return staff, sessions

    def test_produces_assignments(self):
        staff, sessions = self._make_data()
        result = ScheduleOptimiser(staff, sessions, population_size=30).run(generations=50)
        assert isinstance(result, Schedule)
        assert len(result.assignments) > 0

    def test_fitness_improves_over_time(self):
        staff, sessions = self._make_data()
        opt = ScheduleOptimiser(staff, sessions, population_size=30)

        log = []
        opt.run(generations=50, on_generation=lambda g, f: log.append(f))
        if len(log) >= 2:
            assert log[-1] >= log[0]

    def test_format_output(self):
        staff, sessions = self._make_data()
        opt = ScheduleOptimiser(staff, sessions, population_size=30)
        result = opt.run(generations=30)
        fmt = opt.format_schedule(result)
        assert "fitness" in fmt
        assert "by_day" in fmt
        assert "by_staff" in fmt

    def test_dbs_noncompliance_penalised(self):
        staff, sessions = self._make_data()
        opt = ScheduleOptimiser(staff, sessions)

        # eve has no DBS — should score worse
        bad = Schedule(assignments=[Assignment("s5", "sess1"), Assignment("s5", "sess2"), Assignment("s5", "sess3")])
        good = Schedule(assignments=[Assignment("s1", "sess1"), Assignment("s1", "sess2"), Assignment("s1", "sess3")])

        assert opt._evaluate(good) > opt._evaluate(bad)


# --- dynamic pricing ---

class TestDynamicPricing:

    def test_normal_conditions(self):
        engine = DynamicPricingEngine()
        r = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=10,
            max_capacity=25, booking_date=datetime(2026, 7, 14),
        ))
        assert 25 <= r.final_price <= 35

    def test_high_demand_raises_price(self):
        engine = DynamicPricingEngine()
        low = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=5,
            max_capacity=25, booking_date=datetime(2026, 7, 14),
        ))
        high = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=23,
            max_capacity=25, booking_date=datetime(2026, 7, 14),
        ))
        assert high.final_price > low.final_price

    def test_early_bird_cheaper(self):
        engine = DynamicPricingEngine()
        early = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=10,
            max_capacity=25, booking_date=datetime(2026, 7, 1),
        ))
        late = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=10,
            max_capacity=25, booking_date=datetime(2026, 7, 20),
        ))
        assert early.final_price < late.final_price

    def test_peak_costs_more(self):
        engine = DynamicPricingEngine()
        normal = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=10,
            max_capacity=25, is_peak_period=False, booking_date=datetime(2026, 7, 14),
        ))
        peak = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=10,
            max_capacity=25, is_peak_period=True, booking_date=datetime(2026, 7, 14),
        ))
        assert peak.final_price > normal.final_price

    def test_stays_within_bounds(self):
        config = PricingConfig(min_price=10, max_price=50)
        engine = DynamicPricingEngine(config)
        r = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=24,
            max_capacity=25, is_peak_period=True, booking_date=datetime(2026, 7, 21),
        ))
        assert 10 <= r.final_price <= 50

    def test_explanation_text(self):
        engine = DynamicPricingEngine()
        r = engine.calculate_price(PricingInput(
            session_date=datetime(2026, 7, 21), current_bookings=24,
            max_capacity=25, is_peak_period=True, booking_date=datetime(2026, 7, 20),
        ))
        assert "high demand" in r.explanation
        assert "peak period" in r.explanation