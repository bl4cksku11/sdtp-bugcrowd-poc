# Database for PDR server

## Schema

```mermaid
classDiagram


class file {
    *fileid bigserial
    filename text
    location text
    checksum text
    filesize bigint
    tags text[]
    extra jsonb
    entry_time timestamp default current_timestamp
}

class account {
    *uid serial
    username text unique
    permission text in ('admin')
}

class subscription {
    *uid int
    *tags text[]
}

class subfiles {
    uid int
    fileid bigint
}


file <|-- subfiles : fileid
subscriber <|-- subfiles: uid
subscriber <|-- subscription: uid
```
