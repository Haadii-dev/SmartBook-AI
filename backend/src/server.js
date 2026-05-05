require("dotenv").config();
const express = require("express");
const cors = require("cors");

const authRoutes = require("./routes/auth");
const sessionRoutes = require("./routes/sessions");
const bookingRoutes = require("./routes/bookings");
const scheduleRoutes = require("./routes/schedule");

const app = express();
const PORT = process.env.PORT || 3000;

// stripe webhook needs raw body before json parsing kicks in
app.use("/api/bookings/webhook", express.raw({ type: "application/json" }));

app.use(cors());
app.use(express.json());

app.get("/health", (req, res) => {
  res.json({ status: "ok", service: "smartbook-api" });
});

app.use("/api/auth", authRoutes);
app.use("/api/sessions", sessionRoutes);
app.use("/api/bookings", bookingRoutes);
app.use("/api/schedule", scheduleRoutes);

app.use((err, req, res, next) => {
  console.error("Unhandled error:", err);
  res.status(500).json({
    error: "Internal server error",
    message: process.env.NODE_ENV === "development" ? err.message : undefined,
  });
});

app.listen(PORT, () => {
  console.log(`SmartBook API running on port ${PORT}`);
});

module.exports = app;