-- What the database holds for reader accounts, and who may read or change each part of it. Run it on the project's
-- database as its owner. Running it again changes nothing that is stored.
--
-- The rules, each held by test_signin.py against a real database:
--   a reader reads and changes only their own votes, ratings and account;
--   what anyone else can learn comes from four functions, each of which reads public votes and nothing else;
--   a private vote is in no count, because a count that moves by one gives the voter away;
--   closing an account removes the sign-in and everything filed under it.
--
-- A new table or function in a Supabase project is open to its API roles by default, so each one here has that taken
-- back before anything is granted. The whole file is one transaction, so there is no moment, on the first run or a
-- later one, at which a table stands without its rules or its trigger.

begin;

create table if not exists public.account (
  id uuid primary key references auth.users (id) on delete cascade,
  name text not null,
  shows text not null,
  of_age boolean not null,
  since timestamptz not null default now(),
  constraint account_shows check (shows in ('public', 'private')),
  constraint account_of_age check (of_age)
);

-- A name is letters of the Latin alphabet with or without accents, digits, single spaces and . ' _ -, and nothing
-- else: no character that cannot be seen, none that reads right to left, none from another alphabet that looks like
-- one of these, and no dot inside a word, which is how a web address is written. Two names are the same name when
-- they differ only in capitals, accents, spaces or punctuation, or in letters that are drawn alike (an i, an l and a
-- 1, because a capital I is drawn as a small l and has to be the same letter as a small i; an O and a 0; rn and m; vv
-- and w), so nobody can vote beside another reader under what looks like that reader's name.
alter table public.account drop constraint if exists account_name;
alter table public.account drop constraint if exists account_name_free;
alter table public.account add constraint account_name check (char_length(name) between 2 and 40
  and name ~ '^[A-Za-z0-9\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u00FF]([A-Za-z0-9\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u00FF.''_-]| (?! ))*$'
  and name !~ ' $' and name !~ '[.][^ ]');
create or replace function public.name_plain(name text) returns text language sql immutable set search_path = '' as $$
  select replace(replace(translate(translate(lower(name), U&'\00C0\00C1\00C2\00C3\00C4\00C5\00C6\00C7\00C8\00C9\00CA\00CB\00CC\00CD\00CE\00CF\00D0\00D1\00D2\00D3\00D4\00D5\00D6\00D8\00D9\00DA\00DB\00DC\00DD\00DE\00DF\00E0\00E1\00E2\00E3\00E4\00E5\00E6\00E7\00E8\00E9\00EA\00EB\00EC\00ED\00EE\00EF\00F0\00F1\00F2\00F3\00F4\00F5\00F6\00F8\00F9\00FA\00FB\00FC\00FD\00FE\00FF', 'aaaaaaaceeeeiiiidnoooooouuuuytsaaaaaaaceeeeiiiidnoooooouuuuyty'), 'i01', 'lol'), 'rn', 'm'), 'vv', 'w')
$$;
create or replace function public.name_key(name text) returns text language sql immutable set search_path = '' as $$
  select regexp_replace(public.name_plain(name), '[^a-z0-9]', '', 'g')
$$;
-- made again each time, because what counts as one name may have changed since the index was made
drop index if exists public.account_name_once;
drop index if exists public.account_name_key;
create unique index account_name_key on public.account (public.name_key(name));

create table if not exists public.vote (
  account uuid not null references public.account (id) on delete cascade,
  page text not null,
  on_page text not null default '',
  vote text not null,
  shows text not null,
  at timestamptz not null default now(),
  primary key (account, page, on_page),
  constraint vote_vote check (vote in ('agree', 'disagree')),
  constraint vote_shows check (shows in ('public', 'private')),
  constraint vote_page check (page ~ '^[a-z0-9][a-z0-9-]{0,99}$' and (on_page = '' or on_page ~ '^[a-z0-9][a-z0-9-]{0,99}$'))
);
create index if not exists vote_public on public.vote (page, on_page) where shows = 'public';

create table if not exists public.support (
  account uuid not null references public.account (id) on delete cascade,
  page text not null,
  value smallint not null,
  shows text not null,
  at timestamptz not null default now(),
  primary key (account, page),
  constraint support_value check (value between 1 and 10),
  constraint support_shows check (shows in ('public', 'private')),
  constraint support_page check (page ~ '^[a-z0-9][a-z0-9-]{0,99}$')
);

-- how many changes an account has made in the current minute, single ones and whole batches counted apart; nobody
-- but the two functions below that hold an account to its pace reads or writes it
create table if not exists public.pace (
  account uuid primary key references auth.users (id) on delete cascade,
  minute timestamptz not null,
  n integer not null,
  batches integer not null default 0
);
alter table public.pace add column if not exists batches integer not null default 0;
-- it is the sign-in that is paced, and not the account, so that trying names before an account exists counts too
alter table public.pace drop constraint if exists pace_account_fkey;
alter table public.pace add constraint pace_account_fkey foreign key (account) references auth.users (id) on delete cascade;

alter table public.account enable row level security;
alter table public.vote enable row level security;
alter table public.support enable row level security;
alter table public.pace enable row level security;

revoke all on public.account, public.vote, public.support, public.pace from public, anon, authenticated;
-- A reader reads their own account and writes it only through open_account and set_account, which count each try at
-- a name. Writing the table directly would let a refusal undo its own count, and names could be tried without end.
grant select on public.account to authenticated;
grant select, insert, update, delete on public.vote, public.support to authenticated;

drop policy if exists own on public.account;
create policy own on public.account for all to authenticated
  using (id = (select auth.uid())) with check (id = (select auth.uid()));
drop policy if exists own on public.vote;
create policy own on public.vote for all to authenticated
  using (account = (select auth.uid())) with check (account = (select auth.uid()));
drop policy if exists own on public.support;
create policy own on public.support for all to authenticated
  using (account = (select auth.uid())) with check (account = (select auth.uid()));


-- one more change by this account in the current minute, and how many that makes
create or replace function public.paced(who uuid) returns integer language plpgsql security definer set search_path = '' as $$
declare k integer;
begin
  insert into public.pace as p (account, minute, n) values (who, date_trunc('minute', now()), 1)
    on conflict (account) do update set n = case when p.minute = excluded.minute then p.n + 1 else 1 end,
                                        batches = case when p.minute = excluded.minute then p.batches else 0 end, minute = excluded.minute
    returning p.n into k;
  if k > 60 then raise exception 'That is more than 60 changes in a minute. Wait a minute and carry on.' using errcode = 'P0001'; end if;
  return k;
end $$;

-- Every change to a vote or a rating passes here, whichever door it came through: the time is the database's, a row
-- keeps the account and page it was made for, and an account is held to 60 changes a minute and 10,000 rows a table.
-- A row written for another account is refused here, before anything is counted, so the refusal says nothing about
-- that account. A vote that is already there is being changed and not added: the change is counted once, as it is
-- made, and the limit on how many an account holds does not stand in its way.
create or replace function public.kept() returns trigger language plpgsql security definer set search_path = '' as $$
declare who uuid := auth.uid(); k integer; there boolean := false; bulk boolean := coalesce(current_setting('ise.bulk', true), '') = '1';
begin
  -- One change at a time for an account, a removal included: a vote put back while its removal is still under way
  -- would be taken for one already there, and so be counted by nobody.
  if tg_op = 'DELETE' then
    perform pg_advisory_xact_lock(hashtextextended(old.account::text, 42));
    return old;
  end if;
  if who is not null then perform pg_advisory_xact_lock(hashtextextended(who::text, 42)); end if;
  if tg_op = 'UPDATE' then
    new.account := old.account; new.page := old.page;
    if tg_table_name = 'vote' then new.on_page := old.on_page; end if;
  end if;
  new.at := now();
  if who is null then return new; end if;
  if tg_op = 'INSERT' then
    if new.account is distinct from who then
      raise exception 'new row violates row-level security policy for table "%"', tg_table_name using errcode = '42501';
    end if;
    if tg_table_name = 'vote' then
      there := exists (select 1 from public.vote t where t.account = who and t.page = new.page and t.on_page = new.on_page);
    else
      there := exists (select 1 from public.support t where t.account = who and t.page = new.page);
    end if;
    if there or bulk then return new; end if;
    perform public.paced(who);
    execute format('select count(*) from public.%I where account = $1', tg_table_name) into k using who;
    if k >= 10000 then raise exception 'An account holds at most 10,000 of these.' using errcode = 'P0001'; end if;
    return new;
  end if;
  if not bulk then perform public.paced(who); end if;
  return new;
end $$;
drop trigger if exists kept on public.vote;
create trigger kept before insert or update or delete on public.vote for each row execute function public.kept();
drop trigger if exists kept on public.support;
create trigger kept before insert or update or delete on public.support for each row execute function public.kept();

-- An account's name passes here. The day it was opened, its id and the age its reader gave are the database's to
-- keep. A name that reads as the site, its maintainer or a moderator is kept back, however it is spelled: the name is
-- split where a capital follows a small letter (AdminTeam), look-alike letters are read as one (name_plain, which is
-- why the words below are spelled with l for i), and then a few words are looked for anywhere in it and a few more
-- as whole words. It is kept back from readers
-- and not from the project's owner, who gives the maintainer his name in the project's own editor:
--   update public.account set name = 'Mike Laub' where id = '<the id of his account>';
create or replace function public.named() returns trigger language plpgsql security definer set search_path = '' as $$
declare who uuid := auth.uid(); skel text; flat text;
begin
  if tg_op = 'UPDATE' then new.id := old.id; new.of_age := old.of_age; new.since := old.since; else new.since := now(); end if;
  if who is null then return new; end if;
  if new.id is distinct from who then
    raise exception 'new row violates row-level security policy for table "account"' using errcode = '42501';
  end if;
  if tg_op = 'INSERT' or new.name is distinct from old.name then
    skel := public.name_plain(regexp_replace(new.name, '([a-z\u00DF-\u00FF])([A-Z\u00C0-\u00DE])', '\1 \2', 'g'));
    flat := regexp_replace(skel, '[^a-z]', '', 'g');
    if flat ~ '(moderator|offlclal|webmaster|helpdesk|ldeastockexchange|mlkelaub|mlchaellaub|myklob)'
       or flat in ('you', 'me', 'publlc', 'prlvate', 'lse', 'laub', 'mlaub')
       or exists (select 1 from unnest(regexp_split_to_array(skel, '[^a-z]+')) w
                  -- admin at the start or the end of a word (Administrator, SiteAdmin), and not inside one (Badminton)
                  where w ~ '^admln' or w ~ 'admlns?$' or w ~ '^sysop'
                     or w in ('staff', 'support', 'owner', 'owners', 'malntalner', 'malntalners', 'mod', 'mods', 'team', 'system', 'root', 'securlty',
                              'anon', 'anonymous', 'everyone', 'everybody', 'nobody', 'deleted', 'www', 'http', 'https')) then
      raise exception 'That name is kept back. Choose another.' using errcode = 'P0001';
    end if;
  end if;
  return new;
end $$;
drop trigger if exists named on public.account;
create trigger named before insert or update on public.account for each row execute function public.named();

-- A change to many rows at once (bringing in what a browser kept, making everything public or private) is counted
-- apart from single changes, four a minute, so that a reader who brings their thumbs in can go straight on voting.
create or replace function public.batch() returns void language plpgsql security definer set search_path = '' as $$
declare who uuid := auth.uid(); k integer;
begin
  if who is null then return; end if;
  insert into public.pace as p (account, minute, n, batches) values (who, date_trunc('minute', now()), 0, 1)
    on conflict (account) do update set batches = case when p.minute = excluded.minute then p.batches + 1 else 1 end,
                                        n = case when p.minute = excluded.minute then p.n else 0 end, minute = excluded.minute
    returning p.batches into k;
  if k > 4 then raise exception 'Wait a minute before doing that again.' using errcode = 'P0001'; end if;
end $$;

create or replace function public.reader() returns uuid language plpgsql stable security invoker set search_path = '' as $$
declare who uuid := auth.uid();
begin
  if who is null then raise exception 'Sign in first.' using errcode = 'P0001'; end if;
  if not exists (select 1 from public.account a where a.id = who) then
    raise exception 'Finish setting up your account first.' using errcode = 'P0001';
  end if;
  return who;
end $$;

create or replace function public.shown(shows text, who uuid) returns text language plpgsql stable security invoker set search_path = '' as $$
begin
  if shows is null then return (select a.shows from public.account a where a.id = who); end if;
  if shows not in ('public', 'private') then raise exception 'A vote is public or private.' using errcode = 'P0001'; end if;
  return shows;
end $$;

create or replace function public.item(page text, on_page text) returns text language sql immutable set search_path = '' as $$
  select page || case when on_page = '' then '' else ' ' || on_page end
$$;


-- ---------------------------------------------------------------------------------------------- a reader's own

create or replace function public.me() returns jsonb language sql stable security invoker set search_path = '' as $$
  select (select jsonb_build_object('id', a.id, 'name', a.name, 'shows', a.shows, 'since', a.since)
          from public.account a where a.id = auth.uid())
$$;

-- Whether a name is somebody else's already, asked by the two functions below after they have counted the try. A
-- name that is taken is answered ({"refused": ...}) and not raised, because an error would undo the count with
-- everything else, and names could then be tried by the hundred to learn which readers have accounts.
create or replace function public.open_account(name text, shows text, of_age boolean) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare who uuid := auth.uid(); want text := btrim(name);
begin
  if who is null or not exists (select 1 from auth.users u where u.id = who) then
    raise exception 'Sign in first.' using errcode = 'P0001';
  end if;
  if of_age is not true then raise exception 'Say that you are old enough for an account first.' using errcode = 'P0001'; end if;
  if shows is null or shows not in ('public', 'private') then
    raise exception 'Choose who sees your votes.' using errcode = 'P0001';
  end if;
  if exists (select 1 from public.account a where a.id = who) then return public.me(); end if;
  perform public.paced(who);
  if exists (select 1 from public.account a where public.name_key(a.name) = public.name_key(want)) then
    return jsonb_build_object('refused', 'That name is taken. Choose another.');
  end if;
  begin
    insert into public.account (id, name, shows, of_age) values (who, want, open_account.shows, true) on conflict (id) do nothing;
  exception
    when unique_violation then raise exception 'That name is taken. Choose another.' using errcode = 'P0001';
    when check_violation or not_null_violation then
      raise exception 'A name is 2 to 40 letters, digits and single spaces, with '' _ or - if you like, and a . only at the end of a word.' using errcode = 'P0001';
  end;
  return public.me();
end $$;

create or replace function public.set_account(name text default null, shows text default null) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare who uuid := public.reader(); want text := btrim(name); was public.account%rowtype;
begin
  if shows is not null and shows not in ('public', 'private') then
    raise exception 'A vote is public or private.' using errcode = 'P0001';
  end if;
  select * into was from public.account a where a.id = who;
  if (want is not null and want is distinct from was.name) or (shows is not null and shows is distinct from was.shows) then
    perform public.paced(who);
  end if;
  if want is not null and want is distinct from was.name
     and exists (select 1 from public.account a where public.name_key(a.name) = public.name_key(want) and a.id <> who) then
    return jsonb_build_object('refused', 'That name is taken. Choose another.');
  end if;
  begin
    update public.account a set name = coalesce(want, a.name), shows = coalesce(set_account.shows, a.shows)
      where a.id = who;
  exception
    when unique_violation then raise exception 'That name is taken. Choose another.' using errcode = 'P0001';
    when check_violation then raise exception 'A name is 2 to 40 letters, digits and single spaces, with '' _ or - if you like, and a . only at the end of a word.' using errcode = 'P0001';
  end;
  return public.me();
end $$;

-- every vote and rating of the reader's, or those on the listed items: {votes: {item: [vote, shows]}, ratings: {page: [value, shows]}}
create or replace function public.mine(ids text[] default null) returns jsonb language plpgsql stable security invoker set search_path = '' as $$
begin
  if cardinality(ids) > 5000 then raise exception 'That is more than 5,000 at once.' using errcode = 'P0001'; end if;
  return jsonb_build_object(
    'votes', coalesce((select jsonb_object_agg(public.item(v.page, v.on_page), jsonb_build_array(v.vote, v.shows, v.at))
                       from public.vote v where v.account = auth.uid()
                         and (ids is null or public.item(v.page, v.on_page) = any (ids))), '{}'::jsonb),
    'ratings', coalesce((select jsonb_object_agg(s.page, jsonb_build_array(s.value, s.shows, s.at))
                         from public.support s where s.account = auth.uid() and (ids is null or s.page = any (ids))), '{}'::jsonb));
end $$;

-- a thumb: `vote` agree or disagree, or null to take it back; `shows` null for the account's own setting
create or replace function public.cast_vote(id text, vote text default null, shows text default null) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare who uuid := public.reader(); p text := split_part(id, ' ', 1); o text := split_part(id, ' ', 2); s text;
begin
  if id !~ '^[a-z0-9][a-z0-9-]{0,99}( [a-z0-9][a-z0-9-]{0,99})?$' then raise exception 'No such page.' using errcode = 'P0001'; end if;
  if vote is null then
    delete from public.vote v where v.account = who and v.page = p and v.on_page = o;
    return jsonb_build_object('id', id, 'vote', null);
  end if;
  if vote not in ('agree', 'disagree') then raise exception 'A vote is agree or disagree.' using errcode = 'P0001'; end if;
  s := public.shown(shows, who);
  insert into public.vote as v (account, page, on_page, vote, shows) values (who, p, o, cast_vote.vote, s)
    on conflict on constraint vote_pkey do update set vote = excluded.vote, shows = case when cast_vote.shows is null then v.shows else excluded.shows end
    returning v.shows into s;
  return jsonb_build_object('id', id, 'vote', vote, 'shows', s);
end $$;

-- how much the reader supports a page, 1 to 10, or null to take it back
create or replace function public.rate(page text, value integer default null, shows text default null) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare who uuid := public.reader(); s text;
begin
  if page !~ '^[a-z0-9][a-z0-9-]{0,99}$' then raise exception 'No such page.' using errcode = 'P0001'; end if;
  if value is null then
    delete from public.support x where x.account = who and x.page = rate.page;
    return jsonb_build_object('page', page, 'value', null);
  end if;
  if value not between 1 and 10 then raise exception 'A rating is a number from 1 to 10.' using errcode = 'P0001'; end if;
  s := public.shown(shows, who);
  insert into public.support as x (account, page, value, shows) values (who, rate.page, rate.value, s)
    on conflict on constraint support_pkey do update set value = excluded.value, shows = case when rate.shows is null then x.shows else excluded.shows end
    returning x.shows into s;
  return jsonb_build_object('page', page, 'value', value, 'shows', s);
end $$;

-- the thumbs and ratings a browser kept before its reader signed in, each added unless the account already has one for that item
create or replace function public.bring(votes jsonb, ratings jsonb, shows text) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare who uuid := public.reader(); a integer := 0; b integer := 0;
begin
  if shows is null or shows not in ('public', 'private') then raise exception 'A vote is public or private.' using errcode = 'P0001'; end if;
  votes := case when jsonb_typeof(votes) = 'object' then votes else '{}'::jsonb end;
  ratings := case when jsonb_typeof(ratings) = 'object' then ratings else '{}'::jsonb end;
  if (select count(*) from jsonb_object_keys(votes)) + (select count(*) from jsonb_object_keys(ratings)) > 5000 then
    raise exception 'That is more than 5,000 at once.' using errcode = 'P0001';
  end if;
  perform public.batch();
  perform pg_advisory_xact_lock(hashtextextended(who::text, 42));
  -- how many of these the account does not hold yet, and whether it has room for them: asked once, here, in place of
  -- once for every row
  select count(*) into a from jsonb_each_text(votes) e
    where e.value in ('agree', 'disagree') and e.key ~ '^[a-z0-9][a-z0-9-]{0,99}( [a-z0-9][a-z0-9-]{0,99})?$'
      and not exists (select 1 from public.vote v where v.account = who and v.page = split_part(e.key, ' ', 1) and v.on_page = split_part(e.key, ' ', 2));
  select count(*) into b from jsonb_each_text(ratings) e
    where e.value ~ '^(10|[1-9])$' and e.key ~ '^[a-z0-9][a-z0-9-]{0,99}$'
      and not exists (select 1 from public.support x where x.account = who and x.page = e.key);
  if a + (select count(*) from public.vote v where v.account = who) > 10000
     or b + (select count(*) from public.support x where x.account = who) > 10000 then
    raise exception 'An account holds at most 10,000 of these.' using errcode = 'P0001';
  end if;
  perform set_config('ise.bulk', '1', true);
  insert into public.vote (account, page, on_page, vote, shows)
    select who, split_part(e.key, ' ', 1), split_part(e.key, ' ', 2), e.value, bring.shows
    from jsonb_each_text(votes) e
    where e.value in ('agree', 'disagree') and e.key ~ '^[a-z0-9][a-z0-9-]{0,99}( [a-z0-9][a-z0-9-]{0,99})?$'
    on conflict do nothing;
  get diagnostics a = row_count;
  insert into public.support (account, page, value, shows)
    select who, e.key, e.value::smallint, bring.shows
    from jsonb_each_text(ratings) e
    where e.value ~ '^(10|[1-9])$' and e.key ~ '^[a-z0-9][a-z0-9-]{0,99}$'
    on conflict do nothing;
  get diagnostics b = row_count;
  perform set_config('ise.bulk', '', true);
  return jsonb_build_object('votes', a, 'ratings', b);
end $$;

-- every vote and rating of the reader's made public, or every one made private
create or replace function public.show_all(shows text) returns jsonb language plpgsql security invoker set search_path = '' as $$
declare who uuid := public.reader(); a integer; b integer;
begin
  if shows is null or shows not in ('public', 'private') then raise exception 'A vote is public or private.' using errcode = 'P0001'; end if;
  perform public.batch();
  perform set_config('ise.bulk', '1', true);
  update public.vote v set shows = show_all.shows where v.account = who and v.shows <> show_all.shows;
  get diagnostics a = row_count;
  update public.support s set shows = show_all.shows where s.account = who and s.shows <> show_all.shows;
  get diagnostics b = row_count;
  perform set_config('ise.bulk', '', true);
  return jsonb_build_object('votes', a, 'ratings', b);
end $$;

-- everything held for the reader, for them to keep
create or replace function public.everything() returns jsonb language sql stable security invoker set search_path = '' as $$
  select jsonb_build_object(
    'account', public.me(),
    'votes', coalesce((select jsonb_agg(jsonb_build_object('page', v.page, 'on', v.on_page, 'vote', v.vote, 'shows', v.shows, 'at', v.at)
                                        order by v.at, v.page, v.on_page) from public.vote v where v.account = auth.uid()), '[]'::jsonb),
    'ratings', coalesce((select jsonb_agg(jsonb_build_object('page', s.page, 'value', s.value, 'shows', s.shows, 'at', s.at)
                                          order by s.at, s.page) from public.support s where s.account = auth.uid()), '[]'::jsonb))
$$;

-- the sign-in and, through it, the account and every vote and rating under it
create or replace function public.close_account() returns jsonb language plpgsql security definer set search_path = '' as $$
declare who uuid := auth.uid();
begin
  if who is null then raise exception 'Sign in first.' using errcode = 'P0001'; end if;
  delete from public.account a where a.id = who;
  delete from auth.users u where u.id = who;
  return jsonb_build_object('closed', true);
end $$;


-- ---------------------------------------------------------------------------- what anyone can learn: public votes

-- the public votes on each listed item: {item: [agree, disagree]}
create or replace function public.counts(ids text[]) returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if cardinality(ids) > 5000 then raise exception 'That is more than 5,000 at once.' using errcode = 'P0001'; end if;
  return coalesce((select jsonb_object_agg(t.id, jsonb_build_array(t.agree, t.disagree)) from (
    select public.item(v.page, v.on_page) as id, count(*) filter (where v.vote = 'agree') as agree, count(*) filter (where v.vote = 'disagree') as disagree
    from public.vote v where v.shows = 'public'
      and (v.page, v.on_page) in (select split_part(i, ' ', 1), split_part(i, ' ', 2) from unnest(ids) i) group by 1) t), '{}'::jsonb);
end $$;

-- The public votes on each listed item with the day of the latest, as rows, for the site's nightly count. The site
-- asks about its own pages, 5,000 at a time. It once asked for every item there is, cut to the 50,000 with the most
-- votes: anybody with an account can vote on an address that is only shaped like a page's, so a few accounts voting
-- on made-up addresses could fill that answer and push the real pages out of it.
drop function if exists public.tally();
create or replace function public.tally(ids text[]) returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if cardinality(ids) > 5000 then raise exception 'That is more than 5,000 at once.' using errcode = 'P0001'; end if;
  return coalesce((select jsonb_agg(jsonb_build_array(t.page, t.on_page, t.agree, t.disagree, t.latest) order by t.page, t.on_page) from (
    select v.page, v.on_page, count(*) filter (where v.vote = 'agree') as agree, count(*) filter (where v.vote = 'disagree') as disagree,
           to_char(max(v.at) at time zone 'UTC', 'YYYY-MM-DD') as latest
    from public.vote v where v.shows = 'public'
      and (v.page, v.on_page) in (select split_part(i, ' ', 1), split_part(i, ' ', 2) from unnest(ids) i)
    group by v.page, v.on_page) t), '[]'::jsonb);
end $$;

-- who voted in public on one item, the latest first
create or replace function public.voters(id text) returns jsonb language sql stable security definer set search_path = '' as $$
  select coalesce((select jsonb_agg(jsonb_build_object('who', t.account, 'name', t.name, 'vote', t.vote, 'day', t.day) order by t.at desc, t.name) from (
    select v.account, a.name, v.vote, v.at, to_char(v.at at time zone 'UTC', 'YYYY-MM-DD') as day
    from public.vote v join public.account a on a.id = v.account
    where v.shows = 'public' and v.page = split_part(voters.id, ' ', 1) and v.on_page = split_part(voters.id, ' ', 2)
    order by v.at desc limit 500) t), '[]'::jsonb)
$$;

-- one account's name with its public votes and ratings, the latest 500 of each, or null when it has none
create or replace function public.voter(who uuid) returns jsonb language sql stable security definer set search_path = '' as $$
  select case when v.votes is null and r.ratings is null then null else
    jsonb_build_object('who', a.id, 'name', a.name, 'votes', coalesce(v.votes, '[]'::jsonb), 'ratings', coalesce(r.ratings, '[]'::jsonb)) end
  from public.account a,
    lateral (select jsonb_agg(jsonb_build_object('id', public.item(x.page, x.on_page), 'vote', x.vote, 'day', to_char(x.at at time zone 'UTC', 'YYYY-MM-DD'))
                              order by x.at desc, x.page, x.on_page) as votes
             from (select * from public.vote x0 where x0.account = a.id and x0.shows = 'public' order by x0.at desc, x0.page, x0.on_page limit 500) x) v,
    lateral (select jsonb_agg(jsonb_build_object('page', y.page, 'value', y.value, 'day', to_char(y.at at time zone 'UTC', 'YYYY-MM-DD'))
                              order by y.at desc, y.page) as ratings
             from (select * from public.support y0 where y0.account = a.id and y0.shows = 'public' order by y0.at desc, y0.page limit 500) y) r
  where a.id = voter.who
$$;


revoke all on function public.kept(), public.named(), public.paced(uuid), public.name_plain(text), public.name_key(text), public.batch(), public.reader(), public.shown(text, uuid), public.item(text, text), public.me(),
  public.open_account(text, text, boolean), public.set_account(text, text), public.mine(text[]), public.cast_vote(text, text, text),
  public.rate(text, integer, text), public.bring(jsonb, jsonb, text), public.show_all(text), public.everything(), public.close_account(),
  public.counts(text[]), public.tally(text[]), public.voters(text), public.voter(uuid) from public, anon, authenticated;
grant execute on function public.name_plain(text), public.name_key(text), public.batch(), public.reader(), public.shown(text, uuid), public.item(text, text), public.me(),
  public.open_account(text, text, boolean), public.set_account(text, text), public.mine(text[]), public.cast_vote(text, text, text),
  public.rate(text, integer, text), public.bring(jsonb, jsonb, text), public.show_all(text), public.everything(), public.close_account()
  to authenticated;
grant execute on function public.item(text, text), public.counts(text[]), public.tally(text[]), public.voters(text), public.voter(uuid)
  to anon, authenticated;

commit;
