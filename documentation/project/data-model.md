---
title: Data model
sidebar_position: 3
status: draft
---

# Data model

This page describes the ServeFlow domain model: the business entities,
their key attributes, and the relationships between them. It's a logical
model. It doesn't define database tables, indexes, or technical fields
such as `created_at`.

The diagrams show business attributes only. Identifiers and references to
other entities aren't attributes: the lines between entities show them.

The model has four areas:

- [Organization and access](#organization-and-access): customers,
  locations, users, and permissions.
- [Menu](#menu): what a customer sells and for how much.
- [Orders and payments](#orders-and-payments): what guests order and how
  they pay.
- [Integrations](#integrations): connections to external systems.

## Organization and access

An **organization** is a ServeFlow customer: one company with one
subscription. An organization has one or more **locations**.

**Countries**, **regions**, and **localities** are the general geographic
entities used by all organizations. A country contains
regions, a region contains localities, and each location is in one
locality. The locality defines the time zone of the location.

A **user** gets access through **role assignments**. Each role assignment
links a user to a role within a scope. The scope is the whole organization,
a geographic area (a country, a region, or a locality), or one location. A
geographic scope covers only the locations of the user's organization in
that area. When the organization opens a new location in the area, users
with that scope get access to it automatically. One user can have several
role assignments.

```mermaid
erDiagram
    Organization ||--|{ Location : has
    Country ||--o{ Region : contains
    Region ||--o{ Locality : contains
    Locality ||--o{ Location : contains
    Organization ||--o{ User : employs
    User ||--|{ RoleAssignment : has
    Role ||--o{ RoleAssignment : "is granted in"

    Organization {
        string name
        string registration_number
        string subscription_plan
    }
    Country {
        string name
        string iso_code
    }
    Region {
        string name
    }
    Locality {
        string name
        string time_zone
    }
    Location {
        string name
        string address
        string currency
        float latitude
        float longitude
        string tax_profile
        string[] languages
    }
    User {
        string name
        string email
        string phone_number
    }
    Role {
        string code
        string[] permissions
    }
    RoleAssignment {
        string scope_type "organization, country, region, locality, location"
        string scope "for example, Vidzeme or Riga Center"
    }
```

| Entity | Description |
|---|---|
| Organization | A ServeFlow customer. Owns its locations, users, menus, and orders. |
| Country | A country in the geographic reference list, for example Latvia. |
| Region | A part of a country, for example Vidzeme. |
| Locality | A city, town, or village, for example Riga. Defines the time zone of its locations. |
| Location | A place that sells and prepares food: a restaurant, café, bar, or dark kitchen. Stores the local settings: address, coordinates, currency, taxes, and languages. |
| User | A person who works with ServeFlow: an owner, manager, waiter, or cook. Guests aren't users. |
| Role | A set of permissions. ServeFlow provides a fixed list of roles. |
| Role assignment | Grants a role to a user within a scope. For example, "Waiter in Riga Center" or "Manager in Vidzeme". |

## Menu

All menu entities belong to one organization. An organization never uses
the menus, menu items, modifiers, or ingredients of another organization.
The diagram doesn't show this ownership.

A **menu item** is anything a customer sells: a dish, a drink, or a
combo. The organization defines each menu item once. **Categories** group
menu items, for example "Soups" or "Drinks". Categories are common for the
whole organization.

A **menu** defines what a sales channel sells and for how much. A menu
includes menu items with their prices and sets the prices of modifiers.
All prices in a menu are in one currency.

Each sales channel of a location uses one menu. One menu can serve many
sales channels and locations. For example, one "Delivery menu (EUR)" can
serve all delivery aggregators in all locations in Latvia.
To change a price in all these channels, a manager changes it once.

**Modifier groups** contain **modifiers**: options that a guest selects
for a menu item. Many menu items can share one modifier group, and one
menu item can have many modifier groups. The type of the group defines
the selection rule:

| Group type | Rule | Example |
|---|---|---|
| Required, one | The guest must select exactly one modifier. | Size: S, M, or L |
| Optional, many | The guest can select any number of modifiers, or none. | Extras: cheese, bacon, jalapeño |

A menu item uses **ingredients** in set quantities. A modifier can add
ingredients: "Extra cheese" adds 30 g of cheese. ServeFlow uses these
quantities to report ingredient usage to the warehouse system. Each menu
item has one recipe for all locations.

Each location has its own list of **unavailable items**: menu items that
guests temporarily can't order, for example because an ingredient ran out.
An unavailable item disappears from all sales channels of that location.

```mermaid
erDiagram
    Location ||--|{ SalesChannel : has
    SalesChannel }o--|| Menu : uses
    Menu }o--|{ MenuItem : "includes (price)"
    Menu }o--o{ Modifier : "sets price of"
    Category ||--o{ MenuItem : groups
    MenuItem }o--o{ ModifierGroup : offers
    ModifierGroup ||--|{ Modifier : contains
    MenuItem }o--o{ Ingredient : "uses (quantity)"
    Modifier }o--o{ Ingredient : "adds (quantity)"
    Location }o--o{ MenuItem : "unavailable items"

    MenuItem {
        string name
        string description
        string image
        string[] allergens
        int preparation_time "minutes"
        string status "active, inactive"
    }
    Category {
        string name
    }
    Menu {
        string name
        string currency
    }
    ModifierGroup {
        string name
        string type "required_one, optional_many"
    }
    Modifier {
        string name
    }
    Ingredient {
        string name
        string unit "g, ml, pcs"
        string warehouse_code
    }
```

| Entity | Description |
|---|---|
| Menu item | A dish, drink, or combo. Has no price: prices come from menus. Has a preparation time that ServeFlow uses for scheduled orders. A menu item can't be deleted, only deactivated, because orders refer to it. An inactive menu item can be activated again. |
| Category | A section of the menu, for example "Soups". |
| Menu | What a sales channel sells and for how much. |
| Modifier group | A set of options for a menu item with a selection rule. |
| Modifier | One option in a modifier group, for example "Large" or "Extra cheese". |
| Ingredient | A product that the kitchen uses. The warehouse code matches the product in the warehouse system. |

Some relationships have their own attributes:

| Relationship | Attribute | Example |
|---|---|---|
| Menu includes menu item | Price | Burger costs 9.50 in the delivery menu |
| Menu sets price of modifier | Price | Extra cheese costs 1.00 in the delivery menu |
| Menu item uses ingredient | Quantity | Burger uses 150 g of beef |
| Modifier adds ingredient | Quantity | Extra cheese adds 30 g of cheese |
| Menu item is unavailable in location | Start time | Burger is unavailable in Riga Center since 14:20 |

### Menu rules

- The currency of a menu matches the currency of every location that uses it.
- If guests, the kitchen, and reports treat two things as the same dish,
  they're one menu item. Different prices in different menus don't create
  a new menu item. A different name, description, or recipe does.

## Orders and payments

Each location has several **sales channels**: the dining room, the
counter, the self-service kiosks, and one channel for each delivery
aggregator. A sales channel belongs to one location. For
example, Riga Center and Old Town both sell through Bolt Food: these are
two sales channels, although the guest sees one restaurant brand in the
app. Each sales channel uses one menu.

An **order** comes from one sales channel, and the sales channel defines
the location of the order. An order contains **order lines**. Each order
line is one menu item with the modifiers that the guest selected.

The kitchen works with order lines, not with whole orders. Each location
has **kitchen stations**, such as the grill or the bar. A kitchen station
prepares the menu items of the categories assigned to it, so each order
line goes to the station of its category. Within one location, each
category belongs to one kitchen station.

A dine-in order can have a **table**. A delivery order from an aggregator
has a **courier pickup**: the details of the aggregator courier who
collects the order.

An order can have several **payments**, for example when guests split
the bill. A payment can have **refunds**.

```mermaid
erDiagram
    Location ||--|{ SalesChannel : has
    SalesChannel }o--|| Menu : uses
    SalesChannel ||--o{ Order : receives
    Location ||--o{ Table : has
    Table |o--o{ Order : "is assigned to"
    Order ||--|{ OrderLine : contains
    OrderLine }o--|| MenuItem : "is for"
    OrderLine }o--o{ Modifier : "has selected (price)"
    Location ||--|{ KitchenStation : has
    KitchenStation }o--o{ Category : prepares
    Order ||--o| CourierPickup : has
    Order ||--o{ Payment : "is paid by"
    Payment ||--o{ Refund : has

    SalesChannel {
        string name
        string type "dining_room, counter, kiosk, aggregator"
    }
    Order {
        string number
        string external_id "order ID in the aggregator"
        string type "dine_in, pickup, delivery"
        string status
        datetime scheduled_for "empty for as soon as possible"
        string guest_name
        string guest_phone
        decimal total
        string currency
    }
    OrderLine {
        int quantity
        decimal unit_price
        string status
        string comment
    }
    KitchenStation {
        string name
    }
    Table {
        string number
        int seats
    }
    CourierPickup {
        string courier_name
        string pickup_code
        string status "assigned, arriving, arrived, picked_up"
        datetime estimated_arrival
    }
    Payment {
        string method "card, apple_pay, google_pay"
        decimal amount
        string currency
        string status
        string provider_reference
    }
    Refund {
        decimal amount
        string reason
        string status
    }
```

| Entity | Description |
|---|---|
| Sales channel | A way one location sells: the dining room, counter, self-service kiosks, or a specific delivery aggregator. |
| Order | A guest order in one location. Stores only the guest contact data that the channel provides. See [Guest data](#guest-data). For statuses, see [Orders](orders.md). |
| Order line | One menu item in an order with its quantity, price, comment, and kitchen status. |
| Kitchen station | A part of the kitchen that prepares certain categories, for example the grill or the bar. |
| Table | A table in the dining room. |
| Courier pickup | Details of the aggregator courier who collects a delivery order. The aggregator reports them. |
| Payment | A payment for an order on a payment terminal: by card, Apple Pay, or Google Pay. |
| Refund | A full or partial refund of a payment. |

Some relationships have their own attributes:

| Relationship | Attribute | Example |
|---|---|---|
| Order line has selected modifier | Price | Extra cheese for 1.00, copied from the menu when the guest placed the order |

### Order rules

- **One order, one location.** One kitchen prepares an order. A guest who
  orders from two locations places two orders.
- **Fixed prices.** An order line copies the prices from the menu when the
  guest places the order. Later menu changes don't change existing orders.
- **Order types by channel:**

  | Sales channel | Order types |
  |---|---|
  | Dining room | Dine-in |
  | Counter, self-service kiosk | Pickup |
  | Delivery aggregator | Delivery, pickup |

- **No own delivery.** ServeFlow doesn't deliver orders. For aggregator
  delivery orders, it tracks the courier pickup.
- **Payments.** ServeFlow records payments only for orders from the dining
  room, counter, and kiosks. Guests pay on payment terminals. For
  aggregator orders, the guest pays the
  aggregator. The aggregator settles with the restaurant under their
  contract, for example by a monthly invoice minus the aggregator fee.
  These settlements are out of scope.

### Guest data

ServeFlow doesn't store guests as a separate entity. An order stores only
the contact data that it needs:

| Sales channel | Guest data in the order |
|---|---|
| Delivery aggregator | First name, and a phone number if the aggregator provides one. ServeFlow doesn't store the delivery address: the aggregator delivers the order. |
| Counter, self-service kiosk | None. The guest collects the order by its number. |
| Dining room | None. A dine-in order can have a table instead. |

## Integrations

A **connection** links a location to an external system. Each connection
type has its own purpose:

| Connection type | What ServeFlow does |
|---|---|
| Delivery aggregator | Creates a sales channel for the location. Receives orders, sends order status updates, and publishes the menu and unavailable items. |
| Warehouse system | Sends ingredient usage for sold menu items. Receives stock levels and marks menu items with missing ingredients as unavailable. |
| Payment provider | Processes payments and refunds for orders from the dining room, counter, and kiosks. |

An organization's IT team or integrator uses **API clients** to call the
ServeFlow API and **webhook subscriptions** to receive events, such as
order status changes.

```mermaid
erDiagram
    Location ||--o{ Connection : has
    Connection ||--o| SalesChannel : creates
    Connection ||--o{ Payment : processes
    Organization ||--o{ ApiClient : has
    Organization ||--o{ WebhookSubscription : has

    Connection {
        string type "aggregator, warehouse, payment"
        string provider
        string external_id "for example, the store ID in the aggregator"
        string status "active, paused, error"
        json settings
    }
    ApiClient {
        string name
        string client_id
        string[] scopes
    }
    WebhookSubscription {
        string url
        string[] entities "order, order_line, payment, refund"
        string[] events "created, status_changed"
        string status "active, disabled"
    }
```

| Entity | Description |
|---|---|
| Connection | A link between a location and an external system. Stores the connection settings and status. |
| API client | Credentials that an integrator uses to call the ServeFlow API. Scopes limit what the client can do. |
| Webhook subscription | An endpoint that receives ServeFlow events, such as order status changes. |

## Model decisions

- **No menu schedules.** A menu is always active. Menus such as "Breakfast
  until 11:00" are out of scope.
- **No table reservations.** Reservations aren't orders, and ServeFlow
  doesn't handle them.
- **Devices aren't entities.** Kitchen displays, waiter tablets, and other
  devices run ServeFlow applications. A device signs in and selects its
  location and, for a kitchen display, its kitchen station. ServeFlow then
  sends the order lines of that station to the device. When a cook marks a
  dish as ready, the application calls the ServeFlow API.
- **One connection for each location.** Each location has its own
  connections to external systems. For example, a chain has a separate
  store for each location in a delivery aggregator. A company that uses
  one warehouse system for all locations has one connection for each
  location.
- **One currency for each location.** The currency is a setting of the
  location. Locations that accept a second currency, for example euros at
  some places in Czechia, are out of scope.
