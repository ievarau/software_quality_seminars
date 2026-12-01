# Dramatic Excuse Generator: Docker Compose

Why Docker Compose is useful, shown with a small example: a web app that needs a
database. We start the same two containers twice:

1. **By hand** with plain `docker` commands: four steps, in the right order.
2. **With Compose**: one file, one command.

The app is the **Dramatic Excuse Generator**, a tiny Shiny for Python app that writes
over-the-top excuses ("My alarm clock went on strike for better working conditions").
The excuses are stored in a **Redis database**, and the app reads them from there.

---

## Contents

1. [The example: an app and its database](#1-the-example-an-app-and-its-database)
2. [What is in this folder](#2-what-is-in-this-folder)
3. [Prerequisite: Docker is installed](#3-prerequisite-docker-is-installed)
4. [The hard way: everything by hand](#4-the-hard-way-everything-by-hand)
5. [The easy way: docker-compose.yml, line by line](#5-the-easy-way-docker-composeyml-line-by-line)
6. [Everything in one command](#6-everything-in-one-command)
7. [Where Compose stops](#7-where-compose-stops)

---

## 1. The example: an app and its database

Real applications usually consist of several parts (app, database, cache, …). In Docker,
each part runs in its **own container**. Our example has two:

| Part | Container | Image | Job |
|---|---|---|---|
| **App** | `excuses` | `excuses:1.0`, built from our `Dockerfile` | Shows the web page, makes up excuses |
| **Database** | `redis` | `redis:alpine`, ready-made from Docker Hub | Holds the list of excuses the app picks from |

```
   Your computer (host)
  ┌──────────────────────────────────────────────────────────────────┐
  │                                                                  │
  │  Browser                 private Docker network                  │
  │  localhost:8000 ──┐    ┌─────────────────────────────────────┐   │
  │                   │    │                                     │   │
  │                   └────┼──▶ excuses (app) ─────▶ redis (db)  │   │
  │                 port   │     port 8000      "redis:6379"     │   │
  │                 8000   │                                     │   │
  │                        └─────────────────────────────────────┘   │
  └──────────────────────────────────────────────────────────────────┘
```

For this to work:

1. **Both containers share a network.** Inside it, a container's name is its hostname.
2. **The app knows where the database is**, through the environment variable
   `REDIS_HOST=redis`.
3. **The database is ready before the app starts.** This is the *dependency*. "Ready"
   means more than "started": a **health check** (`redis-cli ping` → `PONG`) tells Docker
   when Redis really answers.

Only the app's port 8000 is open to your computer; the database stays inside the network.
On its first start, the app fills the empty database with its default excuses; after
that, every click reads the excuses from Redis. Without a database (e.g.
`shiny run app.py`), the app uses its built-in list.

---

## 2. What is in this folder

```
excuses/
├── app.py                 # the Shiny app; reads excuses from Redis if REDIS_HOST is set
├── requirements.txt       # Python dependencies (shiny, redis), pinned versions
├── Dockerfile             # recipe for the app image
├── .dockerignore          # files Docker should NOT copy into the image
├── docker-compose.yml     # the whole setup: app + database
└── README.md              # this guide
```

---

## 3. Prerequisite: Docker is installed

```bash
docker --version          # e.g. "Docker version 28.x"
docker compose version    # Compose plugin is installed
docker run hello-world    # works without sudo
```

Use `docker compose` (with a space), not the old `docker-compose`. Installation help:
<https://docs.docker.com/engine/install/>.

All commands below run in the project folder:

```bash
cd ~/software_quality/excuses
```

---

## 4. The hard way: everything by hand

Four steps. Every one is needed, and the **order matters**.

### Step 1: create a network

```bash
docker network create excuses-net
```

Containers on the same network reach each other **by name**.

### Step 2: start the database, with a health check

```bash
docker run -d --name redis --network excuses-net \
  --health-cmd "redis-cli ping" --health-interval 5s \
  redis:alpine
```

| Part | Meaning |
|---|---|
| `-d` | *detached*: run in the background, print the container ID, return the terminal |
| `--name redis` | container name, also its hostname on the network |
| `--network excuses-net` | join the network from step 1 |
| `--health-cmd "redis-cli ping"` | how Docker checks that Redis really answers |
| `--health-interval 5s` | check every 5 seconds |
| `redis:alpine` | ready-made image from Docker Hub (downloaded the first time) |

### Step 3: build the app image

```bash
docker build -t excuses:1.0 .
```

Builds the image from the `Dockerfile` in this folder (`.`) and names it `excuses:1.0`.

### Step 4: start the app

```bash
docker run -d --name excuses --network excuses-net \
  -p 8000:8000 \
  -e REDIS_HOST=redis \
  --restart unless-stopped \
  excuses:1.0
```

| Part | Meaning |
|---|---|
| `--network excuses-net` | same network as the database |
| `-p 8000:8000` | **host port : container port**: localhost:8000 goes to the app |
| `-e REDIS_HOST=redis` | where the database is (the container name from step 2) |
| `--restart unless-stopped` | restart automatically after a crash or reboot |

### Open the app

Because of `-d`, the app runs in the background and nothing opens by itself. Open
**<http://localhost:8000>** in your browser and click **"Make something up!"**.



### All four steps as one block

```bash
docker network create excuses-net
docker run -d --name redis --network excuses-net \
  --health-cmd "redis-cli ping" --health-interval 5s redis:alpine
docker build -t excuses:1.0 .
docker run -d --name excuses --network excuses-net -p 8000:8000 \
  -e REDIS_HOST=redis --restart unless-stopped excuses:1.0
```

### Clean up by hand

```bash
docker rm -f excuses redis          # stop + delete both containers
docker network rm excuses-net       # delete the network
```

**Do this before section 6**, otherwise the name `excuses` and port 8000 are still taken.

---

## 5. The easy way: docker-compose.yml, line by line

All flags from section 4 move into one file:

```yaml
services:
  excuses:
    build: .
    image: excuses:1.0
    container_name: excuses
    ports:
      - "8000:8000"        # host:container
    environment:
      - REDIS_HOST=redis   # the service name below is also its hostname
    depends_on:
      redis:
        condition: service_healthy   # wait until the database answers
    restart: unless-stopped

  redis:
    image: redis:alpine    # ready-made database image from Docker Hub
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]   # healthy = answers "PONG"
      interval: 5s
```

| Line | What it does | By hand (section 4) |
|---|---|---|
| `services:` | the containers that belong together | (kept in your head) |
| `build: .` | build the image from the `Dockerfile` here | `docker build .` (step 3) |
| `image: excuses:1.0` | name of the built image | `-t excuses:1.0` |
| `container_name: excuses` | fixed container name | `--name excuses` |
| `ports: - "8000:8000"` | open the app on localhost:8000 | `-p 8000:8000` |
| `environment: - REDIS_HOST=redis` | where the database is | `-e REDIS_HOST=redis` |
| `depends_on: … service_healthy` | **start the app only once Redis is healthy** | (no equivalent: you start them in the right order yourself) |
| `restart: unless-stopped` | restart after crash or reboot | `--restart unless-stopped` |
| `image: redis:alpine` | ready-made database image | `docker run … redis:alpine` (step 2) |
| `healthcheck: test: [...]` | how to check that Redis answers | `--health-cmd "redis-cli ping"` |
| `interval: 5s` | how often to check | `--health-interval 5s` |
| *(nothing)* | network created automatically | `docker network create` (step 1) |

What you no longer write at all:

- **The network:** Compose creates one per project (`excuses_default`); services reach
  each other by **service name**, which is why `REDIS_HOST=redis` works.
- **The order:** `depends_on` starts Redis first. `condition: service_healthy` also
  **waits for the health check**; without it, Compose would only wait until Redis has
  *started*, not until it is *ready*.
- **The clean-up:** `docker compose down` knows what belongs to the project.

The Redis container has no `container_name`, so Compose names it `excuses-redis-1`
(`<folder>-<service>-<number>`). Compose commands use the service name (`redis`).

---

## 6. Everything in one command

Network, database, build and app, all from section 4:

```bash
docker compose up -d --build
```

| Part | Meaning |
|---|---|
| `up` | create and start everything in `docker-compose.yml` |
| `-d` | in the background (without it, all logs show live; Ctrl+C stops everything) |
| `--build` | rebuild the app image first if the code changed |

The output shows the dependency at work:

```
 Network excuses_default     Created
 Container excuses-redis-1   Started
 Container excuses-redis-1   Waiting
 Container excuses-redis-1   Healthy
 Container excuses           Starting
 Container excuses           Started
```

Open **<http://localhost:8000>**. Add `--wait` to return only once every service is
healthy: `docker compose up -d --build --wait`.

Stop and remove everything (both containers and the network):

```bash
docker compose down
```

---

## 7. Where Compose stops

Compose runs everything on **one machine**. To spread containers over many servers,
move them when a machine fails, or scale automatically, you need an *orchestrator* such
as **Kubernetes**. Compose is the right tool for development, demos, testing and small
single-server deployments.
