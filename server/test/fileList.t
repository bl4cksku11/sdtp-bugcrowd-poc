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
# Get default file list
#
$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin'})
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "expires"  => 15780000,
        "extra"    => undef,
        "fileid"   => 1,
        "name"     => "file1",
        "size"     => 0,
        "tags"     => {
          "Collection" => 5,
          "ESDT"       => "MOD04",
          "Type"       => "Browse"
        }
      },
      {
        "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "expires"  => 15780001,
        "extra"    => undef,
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
# Verify Max Files works
#
$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' } => form => { maxfiles => 1 })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "expires"  => 15780000,
        "extra"    => undef,
        "fileid"   => 1,
        "name"     => "file1",
        "size"     => 0,
        "tags"     => {
          "Collection" => 5,
          "ESDT"       => "MOD04",
          "Type"       => "Browse"
        }
      }
    ]
  );

#
# Verify startfileid works
#

$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' } => form => { startfileid => 1 })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "expires"  => 15780001,
        "extra"    => undef,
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
# Try tag limits
#
$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' } => form => { Collection => 6 })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "checksum" => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "expires"  => 15780001,
        "extra"    => undef,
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

$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' } => form => { Collection => 7 })
  ->status_is(404)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->content_is('');

$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin' } => form => { Collection => 6, Type => 'Browse' })
  ->status_is(404)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->content_is('');

done_testing();
