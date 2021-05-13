-- 1 up
CREATE TABLE file (
  fid      INTEGER       NOT NULL PRIMARY KEY AUTOINCREMENT,
  name     VARCHAR(256)  NOT NULL,
  location VARCHAR(2048) NOT NULL,
  checksum VARCHAR(256)  NOT NULL,
  size     BIGINT        NOT NULL,
  expires  BIGINT        NOT NULL,
  extra    TEXT,
  UNIQUE(name, location, checksum, size)
);
CREATE INDEX idx_file_name ON file(name);
CREATE INDEX idx_file_expires ON file(expires);

CREATE TABLE filetags (
  fid BIGINT       NOT NULL,
  tag VARCHAR(128) NOT NULL,
  PRIMARY KEY (fid, tag),
  FOREIGN KEY (fid) REFERENCES file(fid) ON DELETE CASCADE
);

CREATE TABLE account (
  uid      INTEGER      NOT NULL PRIMARY KEY AUTOINCREMENT,
  username VARCHAR(256) NOT NULL UNIQUE,
  role     VARCHAR(64)           CHECK(role in ('admin', 'provider', 'subscriber'))
);
CREATE INDEX idx_account_username ON account(username);

CREATE TABLE subscription (
  sid TEXT         NOT NULL,
  uid BIGINT,
  tag VARCHAR(128) NOT NULL,
  PRIMARY KEY (sid, tag),
  FOREIGN KEY (uid) REFERENCES account(uid) ON DELETE CASCADE
);

CREATE TABLE subfiles (
  uid BIGINT NOT NULL,
  fid BIGINT NOT NULL,
  PRIMARY KEY (uid, fid),
  FOREIGN KEY (fid) REFERENCES file(fid) ON DELETE CASCADE,
  FOREIGN KEY (uid) REFERENCES account(uid) ON DELETE CASCADE
);

CREATE TABLE pending_accounts (
  uid         INTEGER      NOT NULL PRIMARY KEY AUTOINCREMENT,
  username    VARCHAR(256) NOT NULL UNIQUE ON CONFLICT IGNORE,
  create_time BIGINT       NOT NULL,
  expire_time BIGINT       NOT NULL
);
CREATE INDEX idx_pending_accounts_create_time ON pending_accounts(create_time);

-- 1 down
DROP TABLE subfiles;
DROP TABLE subscription;
DROP INDEX idx_account_username;
DROP TABLE account;
DROP TABLE filetags;
DROP INDEX idx_file_expires;
DROP INDEX idx_file_name;
DROP TABLE file;
