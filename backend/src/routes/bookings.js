const express = require("express");
const { authenticate } = require("../middleware/authMiddleware");

const router = express.Router();

const stripe = process.env.STRIPE_SECRET_KEY
  ? require("stripe")(process.env.STRIPE_SECRET_KEY)
  : null;

const bookings = [];

router.post("/", authenticate, async (req, res) => {
  try {
    const { sessionId, childName, childAge, emergencyContact } = req.body;
    if (!sessionId || !childName) {
      return res.status(400).json({ error: "Session ID and child name are required" });
    }

    const booking = {
      id: `book_${Date.now()}`, userId: req.user.id, sessionId, childName, childAge,
      emergencyContact, status: "pending_payment", createdAt: new Date().toISOString(),
      stripeSessionId: null,
    };

    if (stripe) {
      const checkout = await stripe.checkout.sessions.create({
        payment_method_types: ["card"],
        line_items: [{
          price_data: {
            currency: "gbp",
            product_data: { name: `SmartBook Session — ${sessionId}`, description: `Booking for ${childName}` },
            unit_amount: 3000,
          },
          quantity: 1,
        }],
        mode: "payment",
        success_url: `${process.env.FRONTEND_URL || "http://localhost:3000"}/booking/success?id=${booking.id}`,
        cancel_url: `${process.env.FRONTEND_URL || "http://localhost:3000"}/booking/cancel`,
        metadata: { bookingId: booking.id, userId: req.user.id },
      });

      booking.stripeSessionId = checkout.id;
      bookings.push(booking);
      return res.status(201).json({ message: "Booking created — complete payment to confirm", booking: { id: booking.id, status: booking.status, checkoutUrl: checkout.url } });
    }

    // no stripe configured — auto confirm for demo
    booking.status = "confirmed";
    bookings.push(booking);
    res.status(201).json({ message: "Booking confirmed (demo mode — no payment required)", booking: { id: booking.id, status: booking.status } });
  } catch (err) {
    res.status(500).json({ error: "Booking failed", details: err.message });
  }
});

// stripe webhook
router.post("/webhook", async (req, res) => {
  if (!stripe) return res.status(200).json({ message: "Stripe not configured" });

  let event;
  try {
    const sig = req.headers["stripe-signature"];
    const secret = process.env.STRIPE_WEBHOOK_SECRET;
    event = (secret && sig) ? stripe.webhooks.constructEvent(req.body, sig, secret) : JSON.parse(req.body.toString());
  } catch (err) {
    return res.status(400).json({ error: "Webhook verification failed" });
  }

  if (event.type === "checkout.session.completed") {
    const bookingId = event.data.object.metadata?.bookingId;
    const booking = bookings.find(b => b.id === bookingId);
    if (booking) {
      booking.status = "confirmed";
      booking.paidAt = new Date().toISOString();
    }
  }

  res.json({ received: true });
});

router.get("/", authenticate, (req, res) => {
  res.json({ bookings: bookings.filter(b => b.userId === req.user.id), total: bookings.filter(b => b.userId === req.user.id).length });
});

router.get("/:id", authenticate, (req, res) => {
  const booking = bookings.find(b => b.id === req.params.id && b.userId === req.user.id);
  if (!booking) return res.status(404).json({ error: "Booking not found" });
  res.json(booking);
});

module.exports = router;