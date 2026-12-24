-- ReKarachi MVP schema. The browser never reads these tables: RLS is on with no policies.
CREATE TABLE areas (id text PRIMARY KEY, name text NOT NULL, lat double precision NOT NULL, lng double precision NOT NULL);
CREATE TABLE crews (id text PRIMARY KEY, name text NOT NULL);
CREATE TABLE profiles (
  clerk_id text PRIMARY KEY,
  role text NOT NULL CHECK (role IN ('user','kabari')),
  display_name text NOT NULL,
  area_id text REFERENCES areas,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE photos (
  id uuid PRIMARY KEY,
  owner_sub text NOT NULL,
  purpose text NOT NULL CHECK (purpose IN ('report','proof','listing')),
  digest text NOT NULL,
  data bytea NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE reports (
  id uuid PRIMARY KEY,
  owner_sub text NOT NULL,
  before_id uuid NOT NULL REFERENCES photos,
  after_id uuid REFERENCES photos,
  area_id text NOT NULL REFERENCES areas,
  lat double precision NOT NULL CHECK (lat BETWEEN -90 AND 90),
  lng double precision NOT NULL CHECK (lng BETWEEN -180 AND 180),
  note text NOT NULL DEFAULT '' CHECK (length(note) <= 240),
  category text NOT NULL,
  suggested_priority text CHECK (suggested_priority IN ('low','medium','high')),
  priority text NOT NULL DEFAULT 'medium' CHECK (priority IN ('low','medium','high')),
  crew_id text REFERENCES crews,
  status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','assigned','in_progress','resolved')),
  version integer NOT NULL DEFAULT 0,
  verified_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX reports_owner ON reports (owner_sub);
CREATE INDEX reports_status_area ON reports (status, area_id);
CREATE TABLE report_events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  report_id uuid NOT NULL REFERENCES reports,
  actor_sub text NOT NULL,
  action text NOT NULL,
  from_status text,
  to_status text NOT NULL,
  note text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX report_events_report ON report_events (report_id);
CREATE TABLE listings (
  id uuid PRIMARY KEY,
  seller_sub text NOT NULL REFERENCES profiles,
  photo_id uuid NOT NULL REFERENCES photos,
  area_id text NOT NULL REFERENCES areas,
  material text NOT NULL,
  weight_mode text NOT NULL CHECK (weight_mode IN ('estimate','manual','unknown')),
  min_kg numeric(10,3) CHECK (min_kg > 0),
  max_kg numeric(10,3) CHECK (max_kg >= min_kg),
  status text NOT NULL DEFAULT 'open' CHECK (status IN ('open','accepted','weight_proposed','sold')),
  version integer NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX listings_feed ON listings (status, area_id, material);
CREATE INDEX listings_seller ON listings (seller_sub);
CREATE TABLE listing_contacts (listing_id uuid PRIMARY KEY REFERENCES listings, phone text NOT NULL, consent_at timestamptz);
CREATE TABLE offers (
  id uuid PRIMARY KEY,
  listing_id uuid NOT NULL REFERENCES listings,
  buyer_sub text NOT NULL REFERENCES profiles,
  rate_pkr_per_kg numeric(12,2) NOT NULL CHECK (rate_pkr_per_kg > 0),
  status text NOT NULL DEFAULT 'open' CHECK (status IN ('open','accepted','declined')),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (listing_id, buyer_sub),
  UNIQUE (id, listing_id)
);
CREATE UNIQUE INDEX offers_one_accepted ON offers (listing_id) WHERE status = 'accepted';
CREATE TABLE pickups (
  listing_id uuid PRIMARY KEY REFERENCES listings,
  offer_id uuid NOT NULL UNIQUE,
  agreed_rate numeric(12,2) NOT NULL CHECK (agreed_rate > 0),
  proposed_kg numeric(10,3) CHECK (proposed_kg > 0),
  final_total numeric(24,2),
  dispute_reason text,
  version integer NOT NULL DEFAULT 0,
  confirmed_at timestamptz,
  FOREIGN KEY (offer_id, listing_id) REFERENCES offers (id, listing_id)
);
CREATE TABLE request_keys (
  actor_sub text NOT NULL, operation text NOT NULL, key text NOT NULL,
  payload_hash text NOT NULL, resource_id uuid NOT NULL,
  PRIMARY KEY (actor_sub, operation, key)
);
INSERT INTO areas VALUES
  ('gulshan','Gulshan-e-Iqbal',24.9180,67.0971),
  ('saddar','Saddar',24.8556,67.0226),
  ('korangi','Korangi',24.8340,67.1370);
INSERT INTO crews VALUES ('east','Crew East'),('west','Crew West');
DO $$
DECLARE t text; r text;
BEGIN
  FOREACH t IN ARRAY ARRAY['areas','crews','profiles','photos','reports','report_events','listings','listing_contacts','offers','pickups','request_keys','schema_migrations'] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t);
    FOREACH r IN ARRAY ARRAY['anon','authenticated'] LOOP
      IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
        EXECUTE format('REVOKE ALL ON public.%I FROM %I', t, r);
      END IF;
    END LOOP;
  END LOOP;
END $$;
