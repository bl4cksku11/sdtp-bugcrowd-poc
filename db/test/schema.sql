-- 999999 up
INSERT INTO file (name, location, checksum, size, expires) VALUES
  ('file1', 'https://some/site', 'md5:d41d8cd98f00b204e9800998ecf8427e', 0, 15780000),
  ('file2', 'https://other/site', 'md5:d41d8cd98f00b204e9800998ecf8427e', 0, 15780001);
INSERT INTO filetags (fid, tag) VALUES
  (1, 'ESDT=MOD04'),
  (1, 'Collection=5'),
  (1, 'Type=Browse'),
  (2, 'ESDT=MOD04'),
  (2, 'Collection=6');
INSERT INTO account (username, role) VALUES
  ('admin', 'admin'),
  ('provider', 'provider'),
  ('subscriber', 'subscriber');
INSERT INTO subscription (sid, uid, tag) VALUES
  ('87462a7e-0474-4dfe-b31c-d0596670e0d3', 1, ''),
  ('f561d3bd-b48b-4b24-bb1c-7eea0218dc67', 2, 'Collection=6'),
  ('5123301a-9d02-4daa-bb4a-2f678c3053ff', 3, 'ESDT=MOD04');
INSERT INTO subfiles (uid, fid) VALUES
  (1, 1),
  (1, 2),
  (2, 2),
  (3, 1),
  (3, 2);
INSERT INTO pending_accounts(username, create_time, expire_time) VALUES
  ('user1', 0, 1),
  ('user2', 1, 2),
  ('user3', 0, 9999999999);
