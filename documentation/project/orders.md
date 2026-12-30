---
title: Orders
sidebar_position: 4
status: draft
---

# Orders

This page describes an order in ServeFlow, what it consists of,
and how its status changes in each business process. For the attributes
of each entity, see [Data model](data-model.md#orders-and-payments).

## Order description

An order is what a guest buys in one location through one sales channel.
For a dine-in order, it's everything that a table orders during one visit.

ServeFlow supports three order types:

| Order type | Sales channels | How the guest gets the order | How the guest pays |
|---|---|---|---|
| Dine-in | Dining room | A waiter serves the dishes at the table | To the waiter, at the end of the visit |
| Pickup | Counter, self-service kiosk, delivery aggregator | The guest collects the order at the counter | Counter or kiosk: when placing the order. Aggregator: to the aggregator |
| Delivery | Delivery aggregator | An aggregator courier collects the order and delivers it | To the aggregator |

## Order attributes

An order has:

- **Order details**: the number, the order type, the status, the guest
  contact data, the total, and the currency. An order from a delivery
  aggregator also has the order number in the aggregator. A dine-in order can have a table.
- **Order lines**: one line for each menu item, with the quantity, the
  price, the selected modifiers, a comment, and the line status. Each
  line goes to the kitchen station that prepares the category of the
  menu item.
- **Scheduled time** (optional): the time when the guest wants to get the
  order. Only orders from a delivery aggregator can have it. The kitchen prepares an order without a
  scheduled time as soon as possible.
- **Related records**: payments and, for a delivery order, the courier
  pickup.

An example of order lines in order:

| Order line | Quantity | Modifiers | Kitchen station |
|---|---|---|---|
| Classic burger | 1 | Extra cheese | Grill |
| Fries | 1 | None | Grill |
| Lemonade | 2 | None | Bar |

The grill and the bar prepare their lines at the same time. The order is
ready when both stations finish.

## Status principles

- **Two levels.** An order has a status, and each order line has its own
  status. The kitchen changes line statuses. ServeFlow derives some order
  statuses from the line statuses.
- **Two lifecycles.** Pickup and delivery orders go through the kitchen
  once. Dine-in orders stay open while the guests are at the table and
  get new lines during the visit. That's why the two lifecycles use
  different statuses.
- **The sales channel defines the start.** The order type defines how the
  guest gets the order. The sales channel defines how the order starts.
  An order from a delivery aggregator needs acceptance by the location.
  An order from the counter or a kiosk doesn't: the guest has already
  paid.
- **Separate statuses for payments and couriers.** A payment and a
  courier pickup have their own statuses. They don't replace the order
  status.
- **Final statuses don't change.** After an order reaches a final status,
  ServeFlow doesn't accept any changes to it.
- **Status history.** ServeFlow saves every status of an order and the time
  when the order got it.

## Order statuses

| Status | Order types | Meaning | Final |
|---|---|---|---|
| `new` | Pickup, Delivery | ServeFlow has received the order from a delivery aggregator. The location hasn't accepted it yet. | No |
| `accepted` | Pickup, Delivery | The location has accepted the order. The kitchen hasn't started it yet. | No |
| `in_preparation` | Pickup, Delivery | At least one order line is in the kitchen. | No |
| `ready` | Pickup, Delivery | All order lines are ready, and the kitchen packed the order for handover. | No |
| `completed` | Pickup, Delivery | The courier or the guest received the order. | Yes |
| `rejected` | Pickup, Delivery | The location has declined an order from a delivery aggregator. | Yes |
| `open` | Dine-in | Guests are at the table. Waiters add order lines and serve dishes. | No |
| `closed` | Dine-in | The guests have paid in full, and the visit is over. | Yes |
| `canceled` | Dine-in, Pickup, Delivery | The waiter or the delivery aggregator has canceled the order. | Yes |

### Pickup and delivery orders

An order from the counter or a kiosk starts as `accepted`: the guest has
already paid, and there is nothing to accept or decline. An order from a
delivery aggregator, for delivery or pickup, starts as `new`.

```mermaid
stateDiagram-v2
    [*] --> new : order from an aggregator
    [*] --> accepted : paid order from the counter or a kiosk
    new --> accepted : location accepts
    new --> rejected : location declines
    new --> canceled : aggregator cancels
    accepted --> in_preparation : first line goes to the kitchen
    accepted --> canceled : aggregator cancels
    in_preparation --> ready : all lines are ready
    in_preparation --> canceled : aggregator cancels
    ready --> completed : handed over
    ready --> canceled : aggregator cancels
    completed --> [*]
    rejected --> [*]
    canceled --> [*]
```

### Dine-in orders

```mermaid
stateDiagram-v2
    [*] --> open
    open --> closed : paid in full, all lines served
    open --> canceled : nothing went to the kitchen
    closed --> [*]
    canceled --> [*]
```

## Order line statuses

| Status | Meaning | Final |
|---|---|---|
| `pending` | The line waits before the kitchen. A waiter holds it for a later course, or the order is scheduled for later. | No |
| `cooking` | The line is on the kitchen display of its station. | No |
| `ready` | The cook has marked the dish as ready. For pickup and delivery, this is the last status of the line unless the aggregator cancels the order. | No |
| `served` | The waiter has served the dish at the table. Dine-in only. | Yes |
| `canceled` | The guest canceled the line before it went to the kitchen, the aggregator canceled the whole order, or the location declined it. | Yes |

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> cooking : sent to the kitchen
    pending --> canceled : guest or aggregator cancels, or location declines
    cooking --> ready : cook marks as ready
    cooking --> canceled : aggregator cancels the order
    ready --> served : waiter serves (dine-in)
    ready --> canceled : aggregator cancels the order
    served --> [*]
    canceled --> [*]
```

The cook only marks dishes as ready. ServeFlow sends a line to the
kitchen, and the line becomes `cooking` at that moment.

## Courier pickup statuses

A delivery order has a courier pickup. The delivery aggregator reports
its status, and ServeFlow shows it to the staff.

| Status | Meaning | Effect on the order |
|---|---|---|
| `assigned` | The aggregator has assigned a courier. | None |
| `arriving` | The courier is on the way to the location. | None |
| `arrived` | The courier is at the location. | None |
| `picked_up` | The courier has collected the order. | The order becomes `completed` |

## Payment and refund statuses

Payments and refunds share the same status model. ServeFlow records them only
for orders from the dining room, counter, and kiosks.

| Status | Meaning | Final |
|---|---|---|
| `pending` | The payment provider is processing the operation. | No |
| `succeeded` | The money has been transferred. | Yes |
| `failed` | The operation didn't go through. To try again, the staff or the guest start a new one. | Yes |

Only a location manager can make a refund. A refund doesn't change the
order status.

## Transitions by business process

The tables show what happens to the order and its lines at each step,
and who or what triggers the step.

### Dine-in order

| Step | Order | Order lines | Trigger | Triggered by |
|---|---|---|---|---|
| 1 | → `open` | | The waiter opens an order for a table. | Waiter |
| 2 | | → `pending` | The waiter adds lines to the order. | Waiter |
| 3 | | `pending` → `cooking` | The waiter sends lines to the kitchen: all at once or one course at a time. The lines appear on the kitchen displays. | Waiter |
| 4 | | `cooking` → `ready` | The cook marks a dish as ready. ServeFlow notifies the waiter. | Cook |
| 5 | | `ready` → `served` | The waiter serves the dish and marks it as served. | Waiter |
| 6 | | | Steps 2–5 repeat during the visit. The guests can order more at any time. | |
| 7 | | | The guests pay in one payment or by splitting the bill. | Waiter |
| 8 | `open` → `closed` | | The waiter closes the order. ServeFlow allows it only when the payments cover the total and every line is `served` or `canceled`. | Waiter |

### Pickup order from the counter or a kiosk

| Step | Order | Order lines | Trigger | Triggered by |
|---|---|---|---|---|
| 1 | → `accepted` | → `pending` | The guest orders and pays at the counter or in a self-service kiosk. ServeFlow creates the order after the payment succeeds. | Cashier or guest |
| 2 | `accepted` → `in_preparation` | `pending` → `cooking` | ServeFlow sends the lines to the kitchen stations right away. The lines appear on the kitchen displays. | ServeFlow |
| 3 | | `cooking` → `ready` | The cook marks a dish as ready. | Cook |
| 4 | `in_preparation` → `ready` | | The last line becomes ready. ServeFlow notifies the cashier and shows the order number on the order status screen, if the location has one. | ServeFlow |
| 5 | `ready` → `completed` | | The guest shows the order number. The cashier hands over the order and marks it as completed. | Cashier |

### Delivery order

| Step | Order | Order lines | Trigger | Triggered by |
|---|---|---|---|---|
| 1 | → `new` | → `pending` | The guest places an order in the aggregator app, and the aggregator sends it to ServeFlow. | Aggregator |
| 2 | `new` → `accepted` | | The staff accept the order, or ServeFlow accepts it automatically. See [Automatic acceptance](#automatic-acceptance). ServeFlow reports the acceptance to the aggregator. | Location staff or ServeFlow |
| 3 | `accepted` → `in_preparation` | `pending` → `cooking` | ServeFlow sends the lines to the kitchen stations right after acceptance. The lines appear on the kitchen displays. | ServeFlow |
| 4 | | `cooking` → `ready` | The cook marks a dish as ready on the kitchen display. | Cook |
| 5 | `in_preparation` → `ready` | | The last line becomes ready. ServeFlow reports it to the aggregator. | ServeFlow |
| 6 | | | The aggregator reports the courier status: `assigned`, `arriving`, `arrived`. The order status doesn't change. | Aggregator |
| 7 | `ready` → `completed` | | The courier collects the order, and the aggregator reports `picked_up`. | Aggregator |

### Pickup order from a delivery aggregator

Steps 1–5 are the same as for the [delivery order](#delivery-order). The
order has no courier pickup.

| Step | Order | Order lines | Trigger | Triggered by |
|---|---|---|---|---|
| 6 | `ready` → `completed` | | The guest shows the order number from the aggregator app. The cashier hands over the order and marks it as completed. ServeFlow reports it to the aggregator. | Cashier |

### Scheduled order

A pickup or delivery order from a delivery aggregator can have a
scheduled time. Such an order goes
through the same steps as a regular order, with one difference: the
lines don't go to the kitchen right after acceptance.

| Step | Order | Order lines | Trigger | Triggered by |
|---|---|---|---|---|
| 3a | Stays `accepted` | Stay `pending` | The order waits. The guest can still cancel it in the aggregator app. | |
| 3b | `accepted` → `in_preparation` | `pending` → `cooking` | The scheduled time minus the preparation time of the order comes. ServeFlow sends the lines to the kitchen stations. | ServeFlow |

The preparation time of an order is the longest preparation time among
its menu items. For example, if the burger takes 15 minutes and the
lemonade takes 3 minutes, an order for 19:00 goes to the kitchen at
18:45.

## Automatic acceptance

A location can turn on automatic acceptance for orders from delivery
aggregators. Before
ServeFlow accepts an order automatically, it checks the ingredient stock
levels that the warehouse system reports:

- If there are enough ingredients for every order line, ServeFlow accepts
  the order.
- If any ingredient is short, ServeFlow doesn't accept the order. The
  order stays `new`, and the staff decide whether to accept or decline
  it.

After acceptance, the location can't cancel an order. The stock check
helps the location avoid accepting orders that it can't prepare.

## Cancellation and rejection

| Who | What | When | Result |
|---|---|---|---|
| Location staff | Decline a pickup or delivery order from a delivery aggregator | While the order is `new` | Order → `rejected`, all its lines → `canceled` |
| Delivery aggregator | Cancels its pickup or delivery order for any reason: the guest canceled it in the app, the location didn't accept it in time, or no courier was found | The aggregator's rules decide | Order and all its lines → `canceled` |
| Guest, through the waiter | Cancels one dish in a dine-in order | While the line is `pending` | Line → `canceled` |
| Waiter | Cancels a dine-in order | While no line has gone to the kitchen | Order → `canceled` |

Rules:

- After a line goes to the kitchen, nobody can cancel it in ServeFlow.
  The only exception is the delivery aggregator.
- ServeFlow doesn't apply the aggregator's cancellation rules. It accepts
  any cancellation from the aggregator, removes the lines from the
  kitchen displays, and notifies the staff.
- If the aggregator cancels an order, all its lines become `canceled`,
  even the ready ones. What the staff do with the prepared dishes is out
  of scope.
- An order from the counter or a kiosk goes to the kitchen right after
  payment, so it can't be canceled.
- Orders from delivery aggregators are canceled as a whole. A guest can't cancel one
  line.
