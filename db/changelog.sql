--liquibase formatted sql

--changeset sdtp:0001 context:prod

CREATE TABLE file (
  fid        bigserial primary key,
  filename   text not null,
  location   text not null,
  checksum   text not null,
  filesize   bigint not null,
  tags       text[],
  extra      jsonb,
  entry_time timestamp default current_timestamp
);

CREATE INDEX on file(filename);
CREATE INDEX on file(entry_time);

CREATE TYPE role AS ENUM ('admin');

CREATE TABLE account (
  uid        serial primary key not null,
  username   text unique not null,
  permission role
);

CREATE TABLE subscription (
  uid  int references account on delete cascade,
  tags text[],
  primary key(uid, tags)
);

CREATE TABLE subfiles (
  uid int references account on delete cascade,
  fid bigint references file on delete cascade,
  primary key (uid, fid)
);
