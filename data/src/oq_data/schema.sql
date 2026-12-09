-- Market database. Idempotent. Large tables carry no keys or indexes: they are rewritten sorted by their read
-- key (see store.SORT_KEYS) so DuckDB's zonemaps skip the blocks a query does not need.
create sequence if not exists series_id_seq;
create sequence if not exists instrument_id_seq;

create table if not exists series (
    id integer primary key default nextval('series_id_seq'),
    provider varchar not null, kind varchar not null, name varchar not null,
    unique (provider, kind, name));
create table if not exists series_point (series_id integer not null, d date not null, v double not null);

-- tz: the clock of the instrument's timestamps as the vendor publishes them (naive wall clock in that zone)
create table if not exists instrument (
    id integer primary key default nextval('instrument_id_seq'),
    provider varchar not null, symbol varchar not null, asset_class varchar not null, tz varchar,
    unique (provider, symbol));
create table if not exists bar_1d (
    instrument_id integer not null, d date not null,
    o double, h double, l double, c double, v double, adj_c double, div double, split double);
create table if not exists bar_1m (
    instrument_id integer not null, ts timestamp not null, o double, h double, l double, c double, v double);
-- vendor-native intraday bars that are not 1m (e.g. 30m, session-aligned 1h)
create table if not exists bar_intraday (
    instrument_id integer not null, freq varchar not null, ts timestamp not null,
    o double, h double, l double, c double, v double);

create table if not exists option_eod (
    instrument_id integer not null, quote_date date not null, expiry date not null, kind varchar not null,
    strike double not null, underlying_last double, bid double, ask double, mid double, last double,
    volume double, open_interest double, iv double, delta double, gamma double, theta double, vega double,
    rho double);
create table if not exists future_eod (
    instrument_id integer not null, trade_date date not null, expiry date, contract varchar not null,
    o double, h double, l double, c double, settle double, v double, oi double);
create table if not exists membership (
    provider varchar not null, index_symbol varchar not null, symbol varchar not null,
    start_d date not null, end_d date);

-- public symphony catalog: `record` is the catalog entry, `tree` the symphony definition (both JSON);
-- `edited_at` is the author's last semantic edit. The official backtest keeps the daily equity curve and the
-- non-zero daily weights per symbol; readers rebuild the wide table.
create table if not exists symphony (
    provider varchar not null, symphony_id varchar not null, name varchar, created_at timestamp,
    edited_at timestamp, node_count integer, rebalance varchar, tickers varchar[], record json, tree json);
create table if not exists symphony_backtest (
    provider varchar not null, symphony_id varchar not null, d date not null, equity double not null);
create table if not exists symphony_weight (
    provider varchar not null, symphony_id varchar not null, d date not null, symbol varchar not null,
    w double not null);

create table if not exists sync_log (
    provider varchar not null, dataset varchar not null, started_at timestamp, finished_at timestamp,
    rows bigint, first varchar, last varchar, status varchar);
