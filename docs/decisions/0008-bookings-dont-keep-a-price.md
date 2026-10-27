# 0008 · Bookings don't keep the price they were booked at

**Date.** 2026-10-26
**Status.** Decided. Found during D08.

**Context.** When the barber changes a service's price, something has to decide what existing bookings show. `Booking` doesn't store a copy of the price at booking time, and no screen shows the price of a booking that already exists.

**Decision.** Drop "existing bookings keep their price" from the Update rule for now. Changing a service's price changes it for new bookings. Existing bookings keep their booked length (stored in `ends_at`) but carry no price of their own.

**Consequences.**
- No schema migration is needed now to add a `price` field to `Booking`.
- If a future release needs a price history or receipts, a migration adding `Booking.price_at_booking` should be written up and built as its own feature.
