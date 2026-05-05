const express = require("express");
const axios = require("axios");
const { authenticate, authorise } = require("../middleware/authMiddleware");

const router = express.Router();
const AI_URL = process.env.AI_ENGINE_URL || "http://localhost:5000";

router.post("/generate", authenticate, authorise("admin"), async (req, res) => {
  try {
    const { staff, sessions, config } = req.body;
    const response = await axios.post(`${AI_URL}/api/generate-schedule`, {
      staff, sessions, config: config || { generations: 200, population_size: 100 },
    });
    res.json({ message: "Schedule generated successfully", schedule: response.data });
  } catch (err) {
    if (err.response) return res.status(502).json({ error: "AI engine error", details: err.response.data });
    res.status(503).json({ error: "AI scheduling engine unavailable", hint: "Make sure the Python engine is running on port 5000" });
  }
});

router.post("/cluster-venues", authenticate, authorise("admin"), async (req, res) => {
  try {
    const response = await axios.post(`${AI_URL}/api/cluster-venues`, req.body);
    res.json(response.data);
  } catch (err) {
    res.status(503).json({ error: "AI engine unavailable" });
  }
});

router.post("/pricing", authenticate, async (req, res) => {
  try {
    const response = await axios.post(`${AI_URL}/api/calculate-price`, req.body);
    res.json(response.data);
  } catch (err) {
    res.status(503).json({ error: "AI engine unavailable" });
  }
});

module.exports = router;