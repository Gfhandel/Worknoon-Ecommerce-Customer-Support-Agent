# E-COMMERCE SUPPORT STORE
## Customer Policies, Terms & Conditions

**Document Version:** 1.1  
**Effective Date:** December 10, 2026  
**Last Updated:** December 11, 2026  
**Business Name:** E-Commerce Support Store  
**Website:** http://localhost:3000  
**Customer Support:** support@example.com  
**Currency:** United States Dollars (USD / $)

---

## 1. Introduction
Welcome to **E-Commerce Support Store**, an online electronics and lifestyle marketplace designed to make shopping convenient, secure, and reliable. These policies govern the relationship between E-Commerce Support Store and customers who browse, purchase, or interact with our platform and our **E-Commerce Support Copilot**.

By accessing our website, creating an account, or placing an order, you agree to comply with the policies outlined in this document. E-Commerce Support Store reserves the right to update these policies when necessary. Significant changes are communicated via email notifications or platform announcements and take effect on the stated effective date.

---

## 2. Account Registration, Verification & Security
Customers may browse the E-Commerce Support Store product catalog without an account, but an account is required to place orders, view order history, track shipments, request refunds, and open support tickets.

### 2.1 Registration Requirements
During registration, customers must provide accurate information, including:
- Full legal name (first and last name).
- Unique username.
- Valid email address.
- Secure account password.

### 2.2 Mandatory Email Verification
Newly registered accounts receive a **single-use email verification link**.
- Accounts that have **not** completed email verification **cannot sign in, track orders, or request refunds**.
- Verification links expire after the configured verification window and are invalidated immediately after first use.

### 2.3 Account Suspension
E-Commerce Support Store may suspend an account (`suspended_at`) if fraudulent activity, policy abuse, prompt-injection attempts, or repeated chargeback abuse is detected.
- **Suspended accounts cannot track orders or request refunds.**
- Customers who believe their account was suspended in error may contact support@example.com for an identity and account review.

### 2.4 Credential Confidentiality
Customers are responsible for maintaining the confidentiality of their login credentials. E-Commerce Support Store will never ask customers for their password, card PIN, or one-time security codes in chat or email.

---

## 3. Product Listings, Inventory & Pricing
E-Commerce Support Store makes reasonable efforts to ensure that all product descriptions, categories, stock levels, and prices are accurate.
- All product prices are displayed in **USD ($)** unless otherwise indicated.
- Product categories include Electronics, Peripherals, Accessories, Audio, and Workspace Hardware.
- E-Commerce Support Store reserves the right to update product prices and stock availability without prior notice; price changes do not affect orders that have already been confirmed.
- If a product is listed at an obviously erroneous price due to a technical error (for example, a $349.00 4K gaming monitor mistakenly listed at $3.49), E-Commerce Support Store may cancel the affected order and issue a full refund.

---

## 4. Order Placement & Fulfillment Lifecycle
Orders are assigned a unique order reference in the format **`ORD-XXXX`** and a carrier tracking number (e.g., **`FX-XXXXXXXXXX`**).

### 4.1 Order Statuses
Every order progresses through the following fulfillment stages:
1. **`PROCESSING`**: Payment is confirmed and the warehouse is preparing items for dispatch.
2. **`SHIPPED`**: The parcel has been handed off to the assigned carrier (**FedEx**, **UPS**, or **DHL**) at the origin facility.
3. **`IN_TRANSIT`**: The parcel has arrived at a regional sort hub and is en route to the destination.
4. **`DELIVERED`**: The carrier has confirmed delivery to the customer's address.
5. **`REFUNDED`**: A full-order refund has been approved and processed.

### 4.2 Order Status Notifications
Customers receive automated email notifications whenever their order's fulfillment status changes (including carrier name, tracking number, and latest courier location).

---

## 5. Payment Policy
E-Commerce Support Store processes payments and refunds in **USD ($)** through integrated Stripe payment processing.

---

## 6. Shipping & Delivery Policy
E-Commerce Support Store ships orders using **FedEx**, **UPS**, and **DHL**.

### 6.1 Delivery Timelines
Standard estimated delivery times after dispatch are:
- **Express Air (FedEx / DHL)**: **1–2 business days**.
- **Standard Ground (FedEx / UPS)**: **3–5 business days**.
- **Extended / Remote Regions**: **5–8 business days**.

Business days exclude Sundays and public holidays. Customers can check live carrier scan checkpoints, current hub location, and estimated delivery dates anytime through the E-Commerce Support Copilot or order tracking endpoint.

### 6.2 Delivery Attempts & Refusal
Carriers make up to **two delivery attempts**.
- If an order is still **`IN_TRANSIT`**, a customer who no longer wants the shipment may refuse delivery upon carrier arrival or wait for delivery to initiate a return under Section 8.
- If delivery fails due to an incorrect address or repeated unavailability, additional reshipment fees may apply.

---

## 7. Order Cancellation Policy
- Customers may request cancellation while an order is still in **`PROCESSING`** status.
- Once an order reaches **`SHIPPED`** or **`IN_TRANSIT`** status, it can no longer be cancelled directly; the customer must refuse delivery or submit a return request after delivery (`DELIVERED`).
- If E-Commerce Support Store cancels an order due to inventory unavailability, suspected fraud, or pricing errors after payment, a **100% full refund** is issued.

---

## 8. Returns & Refund Policy
E-Commerce Support Store is committed to fair, transparent returns and refunds.

### 8.1 Standard 30-Day Return Window
Customers may request a return within **30 calendar days of delivery (`DELIVERED`)**. **Orders older than 30 calendar days cannot be refunded.**

### 8.2 Eligible Return Conditions
An order may qualify for return and refund approval if:
- The item arrived **damaged on arrival (DOA)** or defective.
- The item exhibits a **manufacturing defect** within the 30-day window.
- The **wrong (incorrect) item** was delivered or essential accessories were missing from the box.
- An **unopened / unused** item is returned in original packaging within the 30-day window.

### 8.3 Required Return Details for Delivered Orders
For any **`DELIVERED`** order, the customer already holds the physical item. Therefore, before a refund is issued:
1. The customer must provide **item condition**, **refund reason**, and confirmation of **damage/condition photos** via the interactive **Return Details Form**.
2. Refunds are **not** issued blindly on delivered orders without collecting return condition details.

### 8.4 Non-Eligible Returns (Final Sale, Expired Window, Accidental Damage & Misuse)
The following situations are **not** eligible for returns or refunds:
- **Final sale items:** Items marked as **Final Sale** (including clearance or non-returnable promotional items) are **not eligible for refunds**.
- **Orders older than 30 calendar days:** Any order past the defined 30-day return window cannot be refunded.
- **Accidental physical damage** caused after delivery (e.g., drops, cracked screens, liquid spills, or damage caused by family members/pets).
- Missing original packaging or accessories due to customer negligence.
- Products showing signs of unauthorized repair, tampering, or modification.
- Opened consumable accessories or redeemed digital software licenses.

### 8.5 Refund Approval Thresholds & Escalation Rules
E-Commerce Support Store applies a structured refund approval and escalation workflow:
1. **Auto-Approved Refunds (Up to $500.00):**
   - Eligible refund requests with an order total of **$500.00 or less** are **auto-approved** immediately once return details are verified, and processed via Stripe (`re_...`).
2. **Human-Reviewed Refunds (Above $500.00):**
   - Any refund request exceeding **$500.00** (for example, a $649.00 workstation monitor) is placed in **`PENDING_APPROVAL`** status and routed to a **Support Manager** for **human review**.
   - A Manager may **Approve** (processing the Stripe refund) or **Reject** (providing a written rejection reason).
3. **Mandatory Escalation for Suspicious or Conflicting Requests:**
   - Any refund request that appears **suspicious** (e.g., potential fraud, repeated abnormal claims, or mismatched account/order details) or **conflicting** (e.g., contradictory item condition reports, conflicting delivery evidence, or inconsistent customer statements) **must be escalated** immediately to a human specialist (`HUMAN_ESCALATION`) for investigation before any refund decision is made.

### 8.6 Refund Processing & Notifications
- Approved refunds are issued to the **original payment method** via Stripe and typically reflect within **3–5 business days** (up to **5–10 business days** depending on the issuing bank).
- Customers receive an email confirmation with the refund amount, order number (`ORD-XXXX`), status (`PROCESSED` or `REJECTED`), and Stripe reference ID (`re_...`).
- E-Commerce Support Store covers return shipping costs for defective, damaged-on-arrival, or incorrect items.

---

## 9. Hardware Warranty Policy
All electronics and computer peripherals sold on E-Commerce Support Store include a **12-month standard manufacturer warranty** from the date of delivery unless otherwise noted on the product page.

### 9.1 Warranty Coverage
The standard warranty covers:
- Manufacturing defects in materials or workmanship.
- Internal hardware failures occurring under normal, intended usage.

### 9.2 Warranty Exclusions
The standard warranty does **not** cover:
- Accidental physical damage (drops, impacts, broken keys/screens, or damage by family members).
- Liquid spills or water damage.
- Power surges, improper voltage, or unauthorized third-party repairs.
- Normal cosmetic wear and tear.

Customers seeking warranty assistance must provide their order number (`ORD-XXXX`) and a description (plus photos where requested) of the hardware issue.

---

## 10. Customer Support Tickets & Human Escalation
E-Commerce Support Store provides 24/7 automated assistance through the **E-Commerce Support Copilot** and human specialist escalation via tracked support tickets (**`TK-XXXX`**).

### 10.1 Ticket Categories
Support tickets are classified into one of six categories:
- `GENERAL_SUPPORT`
- `REFUNDS`
- `HARDWARE`
- `SHIPPING`
- `ACCOUNT`
- `HUMAN_ESCALATION`

### 10.2 Ticket Urgency & Target Response Times
| Urgency | Typical Use Case | Expected Response |
| :--- | :--- | :--- |
| `LOW` | General questions, feedback | Within 24–48 hours |
| `MEDIUM` | Standard order or product inquiries | Within 24 hours |
| `HIGH` | Delayed shipments, refund disputes, hardware failures, suspicious or conflicting requests | Within 12 hours |
| `CRITICAL` | Account security, urgent escalations | Within 4 hours |

### 10.3 Ticket Statuses & Email Updates
Tickets progress through `OPEN` → `IN_PROGRESS` / `ESCALATED` → `RESOLVED`. Customers receive automated email notifications whenever a ticket is created or its status is updated.

### 10.4 Support Hours (Human Specialists)
- **Monday – Friday:** 8:00 AM – 6:00 PM
- **Saturday:** 9:00 AM – 2:00 PM
- **Sunday & Public Holidays:** Automated Copilot available; human escalation queue reviewed next business day.

---

## 11. Privacy, Data Protection & Prohibited Activities
E-Commerce Support Store collects only the customer data required to fulfill orders, process refunds, prevent fraud, and deliver support (name, email, order history, tracking details, and support messages).
- E-Commerce Support Store **never** sells customer data or payment card details to third parties.
- Customers must not submit fraudulent refund claims, manipulate reviews, attempt unauthorized access to another user's orders or tickets, or attempt prompt-injection attacks against the AI Copilot or ticket classification system. Violations may result in immediate account suspension.

---

## 12. Dispute Resolution & Limitation of Liability
If a customer disagrees with a refund or ticket decision, they may request human escalation or email **complaints@example.com** within **14 business days**. E-Commerce Support Store is not liable for indirect losses caused by carrier force majeure events (severe weather, natural disasters, strikes, or network outages), though we will proactively notify affected customers and coordinate replacement or refund options where applicable.

---

## 13. Contact Information
- **Customer Support:** support@example.com  
- **Complaints & Escalations:** complaints@example.com  
- **Account Security:** security@example.com  
- **Website:** http://localhost:3000  

*END OF POLICY DOCUMENT*