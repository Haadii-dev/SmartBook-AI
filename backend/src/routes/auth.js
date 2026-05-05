const express = require("express");
const bcrypt = require("bcryptjs");
const { generateToken } = require("../middleware/authMiddleware");

const router = express.Router();

// in-memory for demo — swap with postgres in production
const users = [];

router.post("/register", async (req, res) => {
  try {
    const { email, password, name, role = "parent" } = req.body;

    if (!email || !password || !name) {
      return res.status(400).json({ error: "Name, email, and password are required" });
    }
    if (users.find(u => u.email === email)) {
      return res.status(409).json({ error: "Email already registered" });
    }

    const hashed = await bcrypt.hash(password, 12);
    const user = { id: `user_${Date.now()}`, email, name, role, password: hashed, createdAt: new Date().toISOString() };
    users.push(user);

    res.status(201).json({
      message: "User registered successfully",
      user: { id: user.id, email: user.email, name: user.name, role: user.role },
      token: generateToken(user),
    });
  } catch (err) {
    res.status(500).json({ error: "Registration failed", details: err.message });
  }
});

router.post("/login", async (req, res) => {
  try {
    const { email, password } = req.body;

    if (!email || !password) {
      return res.status(400).json({ error: "Email and password are required" });
    }

    const user = users.find(u => u.email === email);
    if (!user) return res.status(401).json({ error: "Invalid credentials" });

    const match = await bcrypt.compare(password, user.password);
    if (!match) return res.status(401).json({ error: "Invalid credentials" });

    res.json({
      message: "Login successful",
      user: { id: user.id, email: user.email, name: user.name, role: user.role },
      token: generateToken(user),
    });
  } catch (err) {
    res.status(500).json({ error: "Login failed", details: err.message });
  }
});

module.exports = router;