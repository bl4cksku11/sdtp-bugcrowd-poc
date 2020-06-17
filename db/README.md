# Database for PDR server

## Schema

```mermaid
classDiagram


class file {
    *fid bigserial
    filename text
    location text
    checksum text
    filesize bigint
    extra clob
    entry_time timestamp default current_timestamp
}

class filetags {
  *fid bigint
  *tag varchar(128)
}

class account {
    *uid bigserial
    username varchar(256) unique not null
    role varchar(64) in ('admin', 'provider', 'subscriber')
}

class subscription {
    *sid blob
    *tag varchar(128)
    uid bigint
}

class subfiles {
    *uid bigintint
    *fid bigint
}


file <|-- subfiles : fid
file <|-- filetags : fid
account <|-- subfiles: uid
account <|-- subscription: uid
```
