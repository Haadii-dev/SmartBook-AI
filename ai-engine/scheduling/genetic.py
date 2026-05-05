"""
Genetic algorithm for staff-to-session scheduling.

Evolves a population of candidate schedules, selecting for constraint
satisfaction (DBS, ratios, availability) and efficiency (cost, workload balance).
"""

import random
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Callable
from enum import Enum


class DayOfWeek(Enum):
    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4


@dataclass
class StaffMember:
    id: str
    name: str
    qualifications: List[str]
    dbs_cleared: bool = True
    available_days: List[DayOfWeek] = field(default_factory=lambda: list(DayOfWeek))
    max_sessions_per_day: int = 3
    hourly_rate: float = 12.50

    @property
    def is_compliant(self) -> bool:
        return self.dbs_cleared


@dataclass
class Session:
    id: str
    name: str
    venue_cluster_id: int
    day: DayOfWeek
    start_hour: int
    duration_hours: int
    min_staff: int
    max_children: int
    required_qualifications: List[str] = field(default_factory=list)
    age_group: str = "5-11"


@dataclass
class Assignment:
    staff_id: str
    session_id: str


@dataclass
class Schedule:
    assignments: List[Assignment]
    fitness: float = 0.0

    def copy(self) -> "Schedule":
        return Schedule(
            assignments=[Assignment(a.staff_id, a.session_id) for a in self.assignments],
            fitness=self.fitness,
        )


class ScheduleOptimiser:
    """
    GA that evolves schedules to find good staff-session allocations.
    
    Hard constraints: DBS compliance, min staff ratios, availability, no double-booking
    Soft constraints: qualification match, cost, workload balance
    """

    # penalty/reward weights
    PEN_NO_DBS = -50.0
    PEN_UNDERSTAFFED = -30.0
    PEN_UNAVAILABLE = -40.0
    PEN_DOUBLE_BOOKED = -45.0
    REW_QUALIFIED = 10.0
    REW_COST = 5.0
    REW_BALANCE = 8.0

    def __init__(self, staff, sessions, population_size=100,
                 mutation_rate=0.15, crossover_rate=0.8, elite_count=5):
        self.staff = {s.id: s for s in staff}
        self.sessions = {s.id: s for s in sessions}
        self.staff_list = staff
        self.session_list = sessions
        self.pop_size = population_size
        self.mut_rate = mutation_rate
        self.cx_rate = crossover_rate
        self.elite_count = elite_count

    def _random_schedule(self) -> Schedule:
        assignments = []
        for sess in self.session_list:
            eligible = [s for s in self.staff_list if sess.day in s.available_days]
            if not eligible:
                eligible = self.staff_list  # will get penalised

            chosen = random.sample(eligible, min(sess.min_staff, len(eligible)))
            for s in chosen:
                assignments.append(Assignment(s.id, sess.id))

        return Schedule(assignments=assignments)

    def _evaluate(self, schedule: Schedule) -> float:
        score = 100.0

        # build lookups
        sess_staff: Dict[str, List[str]] = {}
        staff_sess: Dict[str, List[str]] = {}
        for a in schedule.assignments:
            sess_staff.setdefault(a.session_id, []).append(a.staff_id)
            staff_sess.setdefault(a.staff_id, []).append(a.session_id)

        # -- hard constraints --
        for sid, staff_ids in sess_staff.items():
            sess = self.sessions[sid]

            for s_id in staff_ids:
                if not self.staff[s_id].dbs_cleared:
                    score += self.PEN_NO_DBS

            if len(staff_ids) < sess.min_staff:
                score += self.PEN_UNDERSTAFFED * (sess.min_staff - len(staff_ids))

            for s_id in staff_ids:
                if sess.day not in self.staff[s_id].available_days:
                    score += self.PEN_UNAVAILABLE

        # double-booking check
        for staff_id, sids in staff_sess.items():
            times = []
            for sid in sids:
                s = self.sessions[sid]
                times.append((s.day, s.start_hour, s.start_hour + s.duration_hours))

            for i in range(len(times)):
                for j in range(i + 1, len(times)):
                    if times[i][0] == times[j][0]:  # same day
                        if times[i][1] < times[j][2] and times[j][1] < times[i][2]:
                            score += self.PEN_DOUBLE_BOOKED

        # -- soft constraints --

        # qualification matching
        for sid, staff_ids in sess_staff.items():
            sess = self.sessions[sid]
            for s_id in staff_ids:
                staff = self.staff[s_id]
                matched = sum(1 for q in sess.required_qualifications if q in staff.qualifications)
                if sess.required_qualifications:
                    score += self.REW_QUALIFIED * (matched / len(sess.required_qualifications))

        # cost efficiency
        total_cost = sum(
            self.staff[a.staff_id].hourly_rate * self.sessions[a.session_id].duration_hours
            for a in schedule.assignments
        )
        max_cost = max(s.hourly_rate for s in self.staff_list) * sum(
            s.duration_hours * s.min_staff for s in self.session_list
        )
        if max_cost > 0:
            score += self.REW_COST * (1 - total_cost / max_cost)

        # workload balance
        if staff_sess:
            counts = [len(v) for v in staff_sess.values()]
            mean_c = sum(counts) / len(counts)
            var = sum((c - mean_c) ** 2 for c in counts) / len(counts)
            score += self.REW_BALANCE * max(0, 1 - var / (mean_c + 1))

        return score

    def _tournament_select(self, pop, k=3):
        return max(random.sample(pop, min(k, len(pop))), key=lambda s: s.fitness)

    def _crossover(self, a: Schedule, b: Schedule) -> Tuple[Schedule, Schedule]:
        if random.random() > self.cx_rate:
            return a.copy(), b.copy()

        # group by session, swap randomly
        a_by = {}
        b_by = {}
        for x in a.assignments:
            a_by.setdefault(x.session_id, []).append(x)
        for x in b.assignments:
            b_by.setdefault(x.session_id, []).append(x)

        all_sids = set(list(a_by.keys()) + list(b_by.keys()))
        c1, c2 = [], []

        for sid in all_sids:
            if random.random() < 0.5:
                c1.extend(a_by.get(sid, []))
                c2.extend(b_by.get(sid, []))
            else:
                c1.extend(b_by.get(sid, []))
                c2.extend(a_by.get(sid, []))

        return (
            Schedule(assignments=[Assignment(x.staff_id, x.session_id) for x in c1]),
            Schedule(assignments=[Assignment(x.staff_id, x.session_id) for x in c2]),
        )

    def _mutate(self, schedule: Schedule) -> Schedule:
        mut = schedule.copy()
        for i in range(len(mut.assignments)):
            if random.random() < self.mut_rate:
                sess = self.sessions[mut.assignments[i].session_id]
                eligible = [s for s in self.staff_list if sess.day in s.available_days and s.dbs_cleared]
                if eligible:
                    mut.assignments[i] = Assignment(random.choice(eligible).id, mut.assignments[i].session_id)
        return mut

    def run(self, generations=200, on_generation=None) -> Schedule:
        pop = [self._random_schedule() for _ in range(self.pop_size)]
        best = None

        for gen in range(generations):
            for s in pop:
                s.fitness = self._evaluate(s)

            pop.sort(key=lambda s: s.fitness, reverse=True)

            if best is None or pop[0].fitness > best.fitness:
                best = pop[0].copy()
                best.fitness = pop[0].fitness

            if on_generation:
                on_generation(gen, pop[0].fitness)

            if pop[0].fitness > 200:
                break

            # next generation
            next_gen = [pop[i].copy() for i in range(self.elite_count)]

            while len(next_gen) < self.pop_size:
                p1 = self._tournament_select(pop)
                p2 = self._tournament_select(pop)
                c1, c2 = self._crossover(p1, p2)
                next_gen.extend([self._mutate(c1), self._mutate(c2)])

            pop = next_gen[:self.pop_size]

        return best

    def format_schedule(self, schedule: Schedule) -> Dict:
        result = {
            "fitness": round(schedule.fitness, 2),
            "total_assignments": len(schedule.assignments),
            "by_day": {},
            "by_staff": {},
            "violations": [],
        }

        for day in DayOfWeek:
            day_items = []
            for a in schedule.assignments:
                sess = self.sessions[a.session_id]
                if sess.day == day:
                    day_items.append({
                        "session": sess.name,
                        "staff": self.staff[a.staff_id].name,
                        "time": f"{sess.start_hour}:00-{sess.start_hour + sess.duration_hours}:00",
                        "venue_cluster": sess.venue_cluster_id,
                    })
            if day_items:
                result["by_day"][day.name] = day_items

        staff_counts: Dict[str, int] = {}
        for a in schedule.assignments:
            staff_counts[a.staff_id] = staff_counts.get(a.staff_id, 0) + 1

        for sid, count in sorted(staff_counts.items(), key=lambda x: -x[1]):
            result["by_staff"][self.staff[sid].name] = {
                "total_sessions": count,
                "dbs_cleared": self.staff[sid].dbs_cleared,
            }

        return result