# LoreWeaver

A relational worldbuilding and story bible system built with Django and PostgreSQL (Supabase) for writers, indie game developers, and tabletop RPG game masters.

## Features
- **Account Management:** User registration, login/logout, role-based dashboards (Admin & Creator), and user profiles.
- **Core Feature (Hardened):** Full CRUD for Universes and Characters with server-side validation, business rules (no duplicate names per creator/universe), role-based access control, record isolation, POST-only deletions with confirmation, and custom 403/404/500 error pages.

## Setup & Installation
1. Clone the repository and enter the project folder.
2. Create and activate a virtual environment:
   ```bash
   py -m venv venv
   venv\Scripts\activate