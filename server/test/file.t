use Test::More;
use Test::Mojo;
use FindBin;

require "$FindBin::Bin/../bin/startup.pl";

my $t = Test::Mojo->new;

#
# Dummy call to ensure schema is loaded
#
$t->get_ok('/sdtp/v1/' => { 'Cert-UID' => 'admin' });

#
# Load Test Data
#
$t->app->pg->migrations->from_file($FindBin::Bin . '/../../db/test/schema.sql')->migrate();

#
# Make sure file request gets a redirect
#
$t->get_ok('/sdtp/v1/files/1' => { 'Cert-UID' => 'admin' })
  ->status_is(302)
  ->header_is('Location' => 'https://some/site');

#
# Make sure you can't access file if you're not subscribed
#
$t->get_ok('/sdtp/v1/files/1' => { 'Cert-UID' => 'provider' })
  ->status_is(404);

#
# Acknowledge (DELETE) a file and make sure it's removed from file list
#
$t->delete_ok('/sdtp/v1/files/1' => { 'Cert-UID' => 'admin' })
  ->status_is(204);

$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "expires"  => '1970-07-02',
        "fileid"   => 2,
        "name"     => "file2",
        "size"     => 0,
        "tags"     => {
          "Collection" => 6,
          "ESDT"       => "MOD04"
        }
      }
    ]
  );

#
# Make sure non-existing user gets a 403
#
$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'blah' })
  ->status_is(403)
  ->header_like('SDTP-TransactionID' => qr/.+/);

#
# Make sure users without 'admin' or 'provider' role gets a 403
#
$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403)
  ->header_like('SDTP-TransactionID' => qr/.+/);

#
# Make sure user with 'admin' or 'provider' role get a 400 for improper JSON
#
$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' })
  ->status_is(400)
  ->header_like('SDTP-TransactionID' => qr/.+/);

$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' })
  ->status_is(400)
  ->header_like('SDTP-TransactionID' => qr/.+/);

$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' } => 'Content')
  ->status_is(400)
  ->header_like('SDTP-TransactionID' => qr/.+/);

$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' } => json => {'random' => 'fields' })
  ->status_is(400)
  ->header_like('SDTP-TransactionID' => qr/.+/);

$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' } => json => {'files' => [ { 'random' => 'fields' }]})
  ->status_is(400)
  ->header_like('SDTP-TransactionID' => qr/.+/);

#
# Add valid files and make sure they end up in correct subscriptions
#
$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' } => json => { 'files' => [
      {
        'name'     => 'file3',
        'location' => 'http://google.com',
        'checksum' => 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size'     => 0,
        'expires'  => '15780001',
        'tags'     => {
          'Collection' => '6',
          'ESDT'       => 'MOD04'
        },
        'extra'    => 'some data for extra field'
      },
      {
        'name'     => 'file4',
        'location' => 'http://yahoo.com',
        'checksum' => 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size'     => 0,
        'expires'  => '1970-07-02 15:20:01',
        'tags'     => {
          'Collection' => '7',
          'ESDT'       => 'MOD04'
        },
        'extra'    => {
          'some'     => 'data'
        }
      },
      {
        'name'     => 'file5',
        'location' => 'http://bing.com',
        'checksum' => 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size'     => 0,
        'expires'  => 15780001,
        'tags'     => {
          'Collection' => '6',
          'ESDT'       => 'MOD03'
        }
      }
    ]})
  ->status_is(204)
  ->header_like('SDTP-TransactionID' => qr/.+/);

  $t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' })
    ->status_is(200)
    ->header_like('SDTP-TransactionID' => qr /.+/)
    ->json_is(
      [
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "fileid"   => 2,
          "name"     => "file2",
          "size"     => 0,
          "tags"     => {
            "Collection" => "6",
            "ESDT"       => "MOD04"
          }
        },
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "extra"    => 'some data for extra field',
          "fileid"   => 3,
          "name"     => "file3",
          "size"     => 0,
          "tags"     => {
            "Collection" => "6",
            "ESDT"       => "MOD04"
          }
        },
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "extra"    => { 'some' => 'data' },
          "fileid"   => 4,
          "name"     => "file4",
          "size"     => 0,
          "tags"     => {
            "Collection" => "7",
            "ESDT"       => "MOD04"
          }
        },
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "fileid"   => 5,
          "name"     => "file5",
          "size"     => 0,
          "tags"     => {
            "Collection" => "6",
            "ESDT"       => "MOD03"
          }
        }
      ]
    );

#
# Make sure you can insert same file multiple times
#
$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' } => json => { 'files' => [
      {
        'name'     => 'file3',
        'location' => 'http://google.com',
        'checksum' => 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size'     => 0,
        'expires'  => 15780001,
        'tags'     => {
          'Collection' => '6',
          'ESDT'       => 'MOD04'
        }
      }
    ]});

  $t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' })
    ->status_is(200)
    ->header_like('SDTP-TransactionID' => qr /.+/)
    ->json_is(
      [
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "fileid"   => 2,
          "name"     => "file2",
          "size"     => 0,
          "tags"     => {
            "Collection" => "6",
            "ESDT"       => "MOD04"
          }
        },
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "extra"    => 'some data for extra field',
          "fileid"   => 3,
          "name"     => "file3",
          "size"     => 0,
          "tags"     => {
            "Collection" => "6",
            "ESDT"       => "MOD04"
          }
        },
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "extra"    => { 'some' => 'data' },
          "fileid"   => 4,
          "name"     => "file4",
          "size"     => 0,
          "tags"     => {
            "Collection" => "7",
            "ESDT"       => "MOD04"
          }
        },
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "fileid"   => 5,
          "name"     => "file5",
          "size"     => 0,
          "tags"     => {
            "Collection" => "6",
            "ESDT"       => "MOD03"
          }
        },
        {
          "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
          "expires"  => '1970-07-02',
          "fileid"   => 6,
          "name"     => "file3",
          "size"     => 0,
          "tags"     => {
            "Collection" => "6",
            "ESDT"       => "MOD04"
          }
        }
      ]
    );

#
# Make sure user with 'admin' or 'provider' role get a 400 with missing fields
#
$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' } => json => { 'files' => [ { 'name' => 'myFile' }]})
  ->status_is(400)
  ->header_like('SDTP-TransactionID' => qr/.+/);

$t->put_ok('/sdtp/v1/files' => { 'Cert-UID' => 'provider' } => json => { 'files' => [ { 'name' => 'myFile' }]})
  ->status_is(400)
  ->header_like('SDTP-TransactionID' => qr/.+/);


done_testing();
