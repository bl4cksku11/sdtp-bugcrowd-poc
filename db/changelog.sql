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

CREATE INDEX file_filename_idx   on file(filename);
CREATE INDEX file_entry_time_idx on file(entry_time);

CREATE TYPE role AS ENUM ('admin', 'provider', 'subscriber');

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

--changeset sdtp:0002 context:test

INSERT INTO file (filename, location, checksum, filesize, tags) VALUES ('file1', 'https://some/site', 'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '{"KEY=file1"}');
INSERT INTO file (filename, location, checksum, filesize, tags) VALUES ('file2', 'https://other/site', 'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '{"KEY=file2"}');

INSERT INTO account (username, permission) VALUES ('admin',      'admin');
INSERT INTO account (username, permission) VALUES ('provider',   'provider');
INSERT INTO account (username, permission) VALUES ('subscriber', 'subscriber');

INSERT INTO subscription (uid, tags) VALUES (1, '{}');
INSERT INTO subscription (uid, tags) VALUES (2, '{"KEY=file1"}');
INSERT INTO subscription (uid, tags) VALUES (3, '{"KEY=file2"}');

INSERT INTO subfiles (uid, fid) VALUES (1, 1);
INSERT INTO subfiles (uid, fid) VALUES (1, 2);
INSERT INTO subfiles (uid, fid) VALUES (2, 1);
INSERT INTO subfiles (uid, fid) VALUES (3, 2);
