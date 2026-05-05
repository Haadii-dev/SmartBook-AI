"""
K-Means venue clustering — groups venues by location and capacity
so staff can be allocated to nearby sites efficiently.
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Venue:
    id: str
    name: str
    latitude: float
    longitude: float
    capacity: int
    has_outdoor_space: bool = False
    has_swimming_pool: bool = False
    equipment_types: Optional[List[str]] = None

    def to_feature_vector(self) -> np.ndarray:
        return np.array([
            self.latitude,
            self.longitude,
            self.capacity,
            int(self.has_outdoor_space),
            int(self.has_swimming_pool),
        ])


@dataclass
class VenueCluster:
    cluster_id: int
    venues: List[Venue]
    centroid_lat: float
    centroid_lng: float
    total_capacity: int

    @property
    def venue_ids(self) -> List[str]:
        return [v.id for v in self.venues]

    def summary(self) -> dict:
        return {
            "cluster_id": self.cluster_id,
            "num_venues": len(self.venues),
            "venues": [{"id": v.id, "name": v.name} for v in self.venues],
            "centroid": {"lat": self.centroid_lat, "lng": self.centroid_lng},
            "total_capacity": self.total_capacity,
        }


class VenueClusterer:
    """Groups venues into clusters using K-means on location + capacity features."""

    def __init__(self, n_clusters: int = 3, random_state: int = 42):
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.scaler = StandardScaler()
        self.model = None

    def _determine_optimal_clusters(self, features: np.ndarray, max_k: int = 8) -> int:
        """Simple elbow method to pick k if not specified."""
        max_k = min(max_k, len(features))
        if max_k < 2:
            return 1

        inertias = []
        for k in range(1, max_k + 1):
            km = KMeans(n_clusters=k, random_state=self.random_state, n_init=10)
            km.fit(features)
            inertias.append(km.inertia_)

        # find where the improvement drops off
        deltas = [inertias[i] - inertias[i + 1] for i in range(len(inertias) - 1)]
        if not deltas:
            return 1

        for i in range(1, len(deltas)):
            if deltas[i] < deltas[0] * 0.3:
                return i + 1

        return min(3, max_k)

    def fit(self, venues: List[Venue], auto_k: bool = False) -> List[VenueCluster]:
        if len(venues) == 0:
            return []

        # edge case: fewer venues than requested clusters
        if len(venues) <= self.n_clusters:
            return [
                VenueCluster(
                    cluster_id=i, venues=[v],
                    centroid_lat=v.latitude, centroid_lng=v.longitude,
                    total_capacity=v.capacity,
                )
                for i, v in enumerate(venues)
            ]

        features = np.array([v.to_feature_vector() for v in venues])
        scaled = self.scaler.fit_transform(features)

        n_clusters = self.n_clusters
        if auto_k:
            n_clusters = self._determine_optimal_clusters(scaled)

        self.model = KMeans(
            n_clusters=n_clusters,
            random_state=self.random_state,
            n_init=10, max_iter=300,
        )
        labels = self.model.fit_predict(scaled)

        clusters = []
        for cid in range(n_clusters):
            cvenues = [v for v, lbl in zip(venues, labels) if lbl == cid]
            if not cvenues:
                continue

            clusters.append(VenueCluster(
                cluster_id=cid,
                venues=cvenues,
                centroid_lat=round(np.mean([v.latitude for v in cvenues]), 6),
                centroid_lng=round(np.mean([v.longitude for v in cvenues]), 6),
                total_capacity=sum(v.capacity for v in cvenues),
            ))

        return clusters

    def predict_cluster(self, venue: Venue) -> int:
        """Which cluster would a new venue fall into?"""
        if self.model is None:
            raise RuntimeError("Call fit() first")

        features = venue.to_feature_vector().reshape(1, -1)
        scaled = self.scaler.transform(features)
        return int(self.model.predict(scaled)[0])