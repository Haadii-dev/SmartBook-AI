const express = require("express");
const { authenticate, authorise } = require("../middleware/authMiddleware");

const router = express.Router();

// demo data
const sessions = [
  { id: "sess_001", name: "Morning Sports Camp", description: "Multi-sport activities including football, cricket, and athletics", venue: "Park Hall Community Centre", date: "2026-07-21", startTime: "09:00", endTime: "12:00", ageGroup: "5-8", maxCapacity: 25, currentBookings: 18, priceGBP: 30.0, staffRequired: 3, requiresDBS: true },
  { id: "sess_002", name: "Afternoon Arts & Crafts", description: "Creative arts session with painting, pottery, and crafts", venue: "Riverside Youth Centre", date: "2026-07-21", startTime: "13:00", endTime: "16:00", ageGroup: "5-11", maxCapacity: 20, currentBookings: 8, priceGBP: 25.0, staffRequired: 2, requiresDBS: true },
  { id: "sess_003", name: "Full Day Adventure", description: "Full day of outdoor activities, team building, and swimming", venue: "Lakeside Activity Centre", date: "2026-07-22", startTime: "09:00", endTime: "16:00", ageGroup: "8-12", maxCapacity: 30, currentBookings: 27, priceGBP: 45.0, staffRequired: 4, requiresDBS: true },
];

router.get("/", (req, res) => {
  const { date, ageGroup, venue } = req.query;
  let filtered = [...sessions];

  if (date) filtered = filtered.filter(s => s.date === date);
  if (ageGroup) filtered = filtered.filter(s => s.ageGroup === ageGroup);
  if (venue) filtered = filtered.filter(s => s.venue.toLowerCase().includes(venue.toLowerCase()));

  res.json({
    sessions: filtered.map(s => ({ ...s, availableSpaces: s.maxCapacity - s.currentBookings, isFull: s.currentBookings >= s.maxCapacity })),
    total: filtered.length,
  });
});

router.get("/:id", (req, res) => {
  const session = sessions.find(s => s.id === req.params.id);
  if (!session) return res.status(404).json({ error: "Session not found" });
  res.json({ ...session, availableSpaces: session.maxCapacity - session.currentBookings, isFull: session.currentBookings >= session.maxCapacity });
});

router.post("/", authenticate, authorise("admin"), (req, res) => {
  const { name, description, venue, date, startTime, endTime, ageGroup, maxCapacity, priceGBP, staffRequired } = req.body;

  const newSession = {
    id: `sess_${Date.now()}`, name, description, venue, date, startTime, endTime,
    ageGroup, maxCapacity, currentBookings: 0, priceGBP, staffRequired, requiresDBS: true,
  };
  sessions.push(newSession);
  res.status(201).json({ message: "Session created", session: newSession });
});

module.exports = router;