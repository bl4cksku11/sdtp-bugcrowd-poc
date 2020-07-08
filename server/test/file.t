use Test::More;
use Test::Mojo;
use FindBin;

require "$FindBin::Bin/../bin/startup.pl";

my $t = Test::Mojo->new;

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

done_testing();
