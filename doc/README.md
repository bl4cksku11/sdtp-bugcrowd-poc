# Science Data Transfer Protocol Summary (SDTP)

See [OpenAPI](doc/openapi.yaml) for precise authoritative definition,
this is an overview and summary of the protocol.

## URLs

The URLs used in the protocol are generally dependent on the version
of the protocol and takes this form:

```
https://<server>/sdtp/<version>/files/...
```

e.g.

```
https://sdtpserver.nasa.gov/sdtp/v1/files
```

## Data Flows

The Science Data Transfer Protocol defines two major data flows:

  1. The Provider describing data files to the server.
  2. The Subscriber retrieving data files from the server.

## 1. Provider sending file description to the server

```mermaid
sequenceDiagram
  participant P as Provider
  participant S as Server
  rect rgb(191,223,255)
    P->>+S: PUT /files
    S->>+P: 204 accepted
  end
```

The JSON description of files sent to the server:
```
{
  files: [
    {
      "name": "file.txt",
      "checksum": "md5:d41d8cd98f00b204e9800998ecf8427e",
      "size": 5678
      "tags": {
        "stream": "prod"
        "Version": "061",
        "ShortName": "INS02A"
      },
      "location": "file:///data/file.txt"
    }
  ]
}
```

The system assigns the next sequential number to the file as its `fileid`.

The set of `tags` for the file will be compared against the
subscriptions and the file added to the subscription list for any
matching users.

Instead of a "file:///data/..." location, if the file is available
through some other server, just pass in it's location
`http://somewhere.com/some/file.txt"` or `s3://something/file.txt`.

When the subscriber requests the file, if the location is a
`file:///data/` it will receive the file's content, otherwise it will
get an HTTP redirect to the specified location.


## 2. Subscriber retrieving files from the server

```mermaid
sequenceDiagram
  participant S as Subscriber
  participant P as Server
  rect rgb(191,223,255)
    S->>+P: GET /files
    P->>-S: JSON list of files
    rect rgb(200,150,255)
      loop For each file {id}
        S->>+P: GET /files/{id}
        P->>-S: contents of file
        S->>+P: DELETE /files/{id}
        P->>-S: 204 deleted file
      end
    end
  end
```

Additional tags can be added to the file list retrieval to filter the
list of files.

e.g.

```
GET /sdtp/v1/files?stream=prod&Version=061&ShortName=INS02A
```

will limit the files to those that include the tags `stream=prod`, `Version=061` and `ShortName=INS02A`.

The returned file list is in JSON:

```
{
  files: [
    {
      "fileid": 1342,
      "name": "file.txt",
      "checksum": "md5:d41d8cd98f00b204e9800998ecf8427e",
      "size": 5678
      "tags": {
        "stream": "prod"
        "Version": "061",
        "ShortName": "INS02A"
      },
      "expires": "2020-09-30"
    }
  ]
}
```

* **fileid** is number unique to this instance of the file.
* **name** of the file
* **checksum** is always of the form `<type>:<hex digits>` The
    checksum types are arbitrary, but 'md5' and 'sha256' are supported
    in the reference implementation.
* **size** is the size of the file in bytes
* **tags** are arbitrary key/value pairs associated with this file
* **expires** has the date this file will be available.  It should be
    available at least through midnight on this date UTC.

After retrieving the file list, each file can be retrieved, possibly
in parallel.

```
GET /sdtp/v1/files/1342
```

The server will either serve the file directly, or redirect to another
URL.  Retrieving files can take place in parallel.

Following retrieval and integrity verification, the file can be
acknowledged with:
```
DELETE /sdtp/v1/files/1342
```

This will remove the file from the subscribers file list.
