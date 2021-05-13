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
# Make sure you get unauthorized if you're not admin
#

$t->get_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->get_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->delete_ok('/sdtp/v1/accounts/1' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->delete_ok('/sdtp/v1/accounts/1' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'provider' } => form => { username => 'blah' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'subscriber' } => form => { username => 'blah' })
  ->status_is(403);

$t->get_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'provider' } => form => { username => 'admin' })
  ->status_is(403);

$t->get_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'subscriber' } => form => { username => 'admin' })
  ->status_is(403);

$t->delete_ok('/sdtp/v1/subscriptions/87462a7e-0474-4dfe-b31c-d0596670e0d3' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->delete_ok('/sdtp/v1/subscriptions/87462a7e-0474-4dfe-b31c-d0596670e0d3' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'provider' } => form => { username => 'admin', 'key' => 'value' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'subscriber' } => form => { username => 'admin', 'key' => 'value' })
  ->status_is(403);

#
# Make sure you get valid list of accounts if you're admin
#
$t->get_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->json_is(
    [
      {
        "uid"      => 1,
        "role"     => "admin",
        "username" => "admin"
      },
      {
        "uid"      => 2,
        "role"     => "provider",
        "username" => "provider"
      },
      {
        "uid"      => 3,
        "role"     => "subscriber",
        "username" => "subscriber"
      }
    ]
  );

#
# Make sure you can delete an account
#
$t->delete_ok('/sdtp/v1/accounts/3' => { 'Cert-UID' => 'admin' })
  ->status_is(204);

$t->get_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->json_is(
    [
      {
        "uid"      => 1,
        "role"     => "admin",
        "username" => "admin"
      },
      {
        "uid"      => 2,
        "role"     => "provider",
        "username" => "provider"
      }
    ]
  );

#
# Make sure you can't create an account with bad role
#
$t->put_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'admin' } => form => { username => 'blah', 'role' => 'blah' })
  ->status_is(400);

#
# Make sure you can create an account
#
$t->put_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'admin' } => form => { username => 'blah', 'role' => 'subscriber' })
  ->status_is(204);

$t->get_ok('/sdtp/v1/accounts' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->json_is('/0' =>
      {
        "uid"      => 1,
        "role"     => "admin",
        "username" => "admin"
      })
  ->json_is('/1' =>
      {
        "uid"      => 2,
        "role"     => "provider",
        "username" => "provider"
      })
  ->json_is('/2/role' => "subscriber")
  ->json_is('/2/username' => "blah")
  ->json_like('/2/uid' => qr/\d+/);

#
# Make sure you can get subscriptions
#
$t->get_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'admin' } => form => { username => 'admin' })
  ->status_is(200)
  ->json_is(
    {
      "87462a7e-0474-4dfe-b31c-d0596670e0d3" => { "" => "" }
    }
  );

#
# Make sure you can delete subscriptions
#
$t->delete_ok('/sdtp/v1/subscriptions/87462a7e-0474-4dfe-b31c-d0596670e0d3' => { 'Cert-UID' => 'admin' })
  ->status_is(204);

$t->get_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'admin' } => form => { username => 'admin' })
  ->status_is(200)
  ->json_is({});

#
# Make sure you can create subscriptions
#
$t->put_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'admin' } => form => { username => 'admin', key => 'value', otherKey => 'otherValue' })
  ->status_is(204);

$t->get_ok('/sdtp/v1/subscriptions' => { 'Cert-UID' => 'admin' } => form => { username => 'admin' })
  ->status_is(200)
  ->content_like(qr/{"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}":/);

done_testing();
