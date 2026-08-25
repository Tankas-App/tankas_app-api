-- Supabase Database Migration for Tankas App (Idempotent)
-- Run this in the Supabase SQL Editor
-- This script can be run multiple times safely

-- Enable PostGIS for location data
create extension if not exists postgis;

-- Drop existing policies first to avoid conflicts
drop policy if exists "Public profiles are viewable by everyone" on profiles;
drop policy if exists "Users can update own profile" on profiles;
drop policy if exists "Issues are viewable by everyone" on issues;
drop policy if exists "Authenticated users can create issues" on issues;
drop policy if exists "Users can update own issues" on issues;
drop policy if exists "Comments are viewable by everyone" on comments;
drop policy if exists "Authenticated users can create comments" on comments;
drop policy if exists "Volunteers are viewable by everyone" on volunteers;
drop policy if exists "Authenticated users can volunteer" on volunteers;
drop policy if exists "Users can update own volunteer status" on volunteers;
drop policy if exists "Volunteers can view discussions" on volunteer_discussions;
drop policy if exists "Volunteers can post discussions" on volunteer_discussions;
drop policy if exists "Equipment is viewable by everyone" on equipment;
drop policy if exists "Pledges are viewable by everyone" on pledges;
drop policy if exists "Authenticated users can create pledges" on pledges;

-- Profiles (Users) - Extends Supabase Auth
create table if not exists profiles (
  id uuid references auth.users on delete cascade primary key,
  username text unique not null,
  display_name text,
  avatar text,
  points int default 0,
  tasks_completed int default 0,
  tasks_reported int default 0,
  areas_cleaned int default 0,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Issues
create table if not exists issues (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references profiles(id),
  title text not null,
  description text,
  location geography(POINT),
  picture_url text,
  priority text default 'medium',
  difficulty text default 'medium',
  status text default 'open',
  points_assigned int default 0,
  resolved_by uuid references profiles(id),
  resolved_at timestamptz,
  resolution_picture_url text,
  resolution_location geography(POINT),
  verification_distance_meters float,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Comments
create table if not exists comments (
  id uuid default gen_random_uuid() primary key,
  issue_id uuid references issues(id) on delete cascade,
  user_id uuid references profiles(id),
  content text,
  created_at timestamptz default now()
);

-- Volunteers
create table if not exists volunteers (
  id uuid default gen_random_uuid() primary key,
  issue_id uuid references issues(id) on delete cascade,
  user_id uuid references profiles(id),
  status text default 'active',
  contribution text,
  is_leader boolean default false,
  group_id text,
  volunteered_at timestamptz default now()
);

-- Volunteer Discussions
create table if not exists volunteer_discussions (
  id uuid default gen_random_uuid() primary key,
  issue_id uuid references issues(id) on delete cascade,
  user_id uuid references profiles(id),
  message text,
  created_at timestamptz default now()
);

-- Equipment
create table if not exists equipment (
  id uuid default gen_random_uuid() primary key,
  name text not null,
  description text,
  available boolean default true,
  created_at timestamptz default now()
);

-- Pledges
create table if not exists pledges (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references profiles(id),
  issue_id uuid references issues(id),
  pledge_type text,
  amount text,
  description text,
  status text default 'active',
  created_at timestamptz default now()
);

-- Create indexes for better performance
create index if not exists idx_issues_status on issues(status);
create index if not exists idx_issues_user_id on issues(user_id);
create index if not exists idx_comments_issue_id on comments(issue_id);
create index if not exists idx_volunteers_issue_id on volunteers(issue_id);
create index if not exists idx_volunteers_user_id on volunteers(user_id);
create index if not exists idx_pledges_issue_id on pledges(issue_id);
create index if not exists idx_volunteer_discussions_issue_id on volunteer_discussions(issue_id);

-- Enable Row Level Security (RLS)
alter table profiles enable row level security;
alter table issues enable row level security;
alter table comments enable row level security;
alter table volunteers enable row level security;
alter table volunteer_discussions enable row level security;
alter table equipment enable row level security;
alter table pledges enable row level security;

-- RLS Policies
-- Profiles
create policy "Public profiles are viewable by everyone" on profiles for select using (true);
create policy "Users can update own profile" on profiles for update using (auth.uid() = id);

-- Issues
create policy "Issues are viewable by everyone" on issues for select using (true);
create policy "Authenticated users can create issues" on issues for insert with check (auth.uid() = user_id);
create policy "Users can update own issues" on issues for update using (auth.uid() = user_id);

-- Comments
create policy "Comments are viewable by everyone" on comments for select using (true);
create policy "Authenticated users can create comments" on comments for insert with check (auth.uid() = user_id);

-- Volunteers
create policy "Volunteers are viewable by everyone" on volunteers for select using (true);
create policy "Authenticated users can volunteer" on volunteers for insert with check (auth.uid() = user_id);
create policy "Users can update own volunteer status" on volunteers for update using (auth.uid() = user_id);

-- Volunteer Discussions
create policy "Volunteers can view discussions" on volunteer_discussions for select using (
  exists (select 1 from volunteers where volunteers.issue_id = volunteer_discussions.issue_id and volunteers.user_id = auth.uid() and volunteers.status = 'active')
);
create policy "Volunteers can post discussions" on volunteer_discussions for insert with check (
  auth.uid() = user_id and exists (select 1 from volunteers where volunteers.issue_id = volunteer_discussions.issue_id and volunteers.user_id = auth.uid() and volunteers.status = 'active')
);

-- Equipment
create policy "Equipment is viewable by everyone" on equipment for select using (true);

-- Pledges
create policy "Pledges are viewable by everyone" on pledges for select using (true);
create policy "Authenticated users can create pledges" on pledges for insert with check (auth.uid() = user_id);
