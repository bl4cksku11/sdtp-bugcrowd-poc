use Test::More;
use Test::Mojo;
use FindBin;

require "$FindBin::Bin/../bin/startup.pl";

my $t = Test::Mojo->new(Mojo::File->new("$FindBin::Bin/../bin/startup.pl"), { cleanup => '5' });

#
# Dummy call to ensure schema is loaded
#
$t->get_ok('/sdtp/v1/' => { 'Cert-UID' => 'admin' });

#
# Load Test Data
#
$t->app->pg->migrations->from_file($FindBin::Bin . '/../../db/test/schema.sql')->migrate();

#
# Make sure default list of pending accounts is as expected
#
$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 1,
        "username"    => "user1"
      },
      {
        "uid"         => 2,
        "username"    => "user2"
      },
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );

#
# Sleep long enough to ensure cleanup runs and then check there is only one pending account
#
sleep(7);
$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );

#
# Test to make sure registration works
#
$t->put_ok('/sdtp/v1/register' => { 'Cert-UID' => 'user4' })
  ->status_is(204)
  ->header_like('SDTP-TransactionID' => qr /.+/);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"      => 3,
        "username" => "user3"
      },
      {
        "uid"      => 4,
        "username" => "user4"
      }
    ]
  );

#
# Add same user 2nd time and make sure it doesn't get added
#
$t->put_ok('/sdtp/v1/register' => { 'Cert-UID' => 'user4' })
  ->status_is(204)
  ->header_like('SDTP-TransactionID' => qr /.+/);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"      => 3,
        "username" => "user3"
      },
      {
        "uid"      => 4,
        "username" => "user4"
      }
    ]
  );

#
# Try to get list of users with no/wrong authentication and make sure we error
#
$t->get_ok('/sdtp/v1/register')
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(401);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'joe' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(403);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'subscriber' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(403);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'provider' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(403);

#
# Delete pending accounts
#
$t->delete_ok('/sdtp/v1/register/4' => { 'Cert-UID' => 'admin' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(204);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );

$t->delete_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(404);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );

$t->delete_ok('/sdtp/v1/register/3' => { 'Cert-UID' => 'joe' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(403);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );

$t->delete_ok('/sdtp/v1/register/3' => { 'Cert-UID' => 'subscriber' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(403);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );

$t->delete_ok('/sdtp/v1/register/3' => { 'Cert-UID' => 'provider' })
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(403);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );

$t->delete_ok('/sdtp/v1/register/3')
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->status_is(401);

$t->get_ok('/sdtp/v1/register' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "uid"         => 3,
        "username"    => "user3"
      }
    ]
  );



done_testing();
