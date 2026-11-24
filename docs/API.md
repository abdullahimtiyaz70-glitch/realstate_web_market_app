# EstateHub API

All endpoints are under `/api`. Mutations require `Content-Type: application/json` and same-origin browser requests. A cookie identifies the user; never send a user ID or role as proof of authorization. Errors return `{ "error": "Human-readable explanation" }` with an appropriate 400/401/403/404/409/415/429 status.

## Accounts

| Method | Path             | Body / response                                                         |
| ------ | ---------------- | ----------------------------------------------------------------------- |
| POST   | `/auth/register` | `{ name, email, password, role?: "seeker" or "provider" }` → `{ user }` |
| POST   | `/auth/login`    | `{ email, password }` → `{ user }` and session cookie                   |
| GET    | `/auth/me`       | `{ user: { id, name, email, role } or null }`                           |
| POST   | `/auth/logout`   | `{}` → revokes cookie session                                           |

Passwords must contain 8–128 characters. Session expiry is seven days; the stored token is hashed. Cross-site mutations are rejected. Authentication endpoints are limited to 60 requests per 15 minutes per IP.

## Public discovery

| Method | Path              | Purpose                                 |
| ------ | ----------------- | --------------------------------------- |
| GET    | `/health`         | Application/database status             |
| GET    | `/meta`           | Active neighbourhoods and categories    |
| GET    | `/properties`     | `{ properties, total, page, pages }`    |
| GET    | `/properties/:id` | `{ property }`, including provider name |

Catalogue query parameters: `q` (name/neighbourhood), `location` (exact neighbourhood), `transaction=buy|rent`, `type=Apartment|Villa|Plot|Commercial`, `minPrice`, `maxPrice` (INR), `bedrooms` (minimum), `sort=recommended|price-asc|price-desc|newest|area-desc`, `page` (starts at 1), and `limit` (1–100, default 9).

```text
/api/properties?q=Whitefield&transaction=buy&type=Apartment&maxPrice=10000000
```

Only active listings are public. Sold/rented listings remain discoverable with their status, but cannot receive new inquiries. Hidden details can be read only by their owner or an administrator.

## Seeker actions

| Method | Path              | Body / response                                                |
| ------ | ----------------- | -------------------------------------------------------------- |
| GET    | `/favourites`     | `{ properties }` for current seeker, excluding hidden listings |
| POST   | `/favourites/:id` | `{}`; idempotently save an active property                     |
| DELETE | `/favourites/:id` | `{}`; remove current seeker’s saved association                |
| POST   | `/inquiries`      | `{ propertyId, message }`; message length 10–2000              |

## Inquiries

`GET /inquiries` returns `{ inquiries }`. Seekers receive only their own records; providers receive records for properties they currently own; administrators can see all. `PATCH /inquiries/:id` accepts `{ reply, status: "replied" or "closed" }` from the responsible provider or administrator. A replied conversation needs a non-empty reply; reply length is at most 2000.

## Listing management

| Method | Path                         | Permission                                                            |
| ------ | ---------------------------- | --------------------------------------------------------------------- |
| GET    | `/manage/properties`         | Provider’s own listings, or all for admin, including inactive records |
| GET    | `/manage/providers`          | Admin: eligible provider IDs, names and emails                        |
| POST   | `/properties`                | Provider/admin: create a listing owned by current user                |
| PATCH  | `/properties/:id`            | Owner-provider/admin: replace editable listing fields                 |
| PATCH  | `/properties/:id/moderation` | Admin: `{ active?: boolean, ownerId?: number }`                       |
| DELETE | `/properties/:id`            | Owner-provider/admin: `{ confirmation: "Exact current title" }`       |

Create and edit bodies include `title`, `location`, `address`, `type`, `transactionType`, `price`, `bedrooms`, `bathrooms`, `area`, `description`, `amenities` (array), `images` (array of allowlisted local image paths), and `status` (`available`, `sold`, `rented`). Prices/areas are positive integers; rooms are integers from 0 to 20. Descriptions require 30–5000 characters. Extra fields are rejected. Inactive listings require admin restoration before provider editing. Ownership assignment requires a provider account.
