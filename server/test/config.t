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
# Make sure /config endpoints are not accessible by anybody but admin users
#
$t->get_ok('/sdtp/v1/config')
  ->status_is(401);

$t->get_ok('/sdtp/v1/config' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->get_ok('/sdtp/v1/config' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/maxFiles/10')
  ->status_is(401);

$t->put_ok('/sdtp/v1/config/maxFiles/10' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/maxFiles/10' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/expiration/10')
  ->status_is(401);

$t->put_ok('/sdtp/v1/config/expiration/10' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/expiration/10' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/cleanup/10')
  ->status_is(401);

$t->put_ok('/sdtp/v1/config/cleanup/10' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/cleanup/10' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/database/sqlite')
  ->status_is(401);

$t->put_ok('/sdtp/v1/config/database/sqlite' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/database/sqlite' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/database/postgres')
  ->status_is(401);

$t->put_ok('/sdtp/v1/config/database/postgres' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->put_ok('/sdtp/v1/config/database/postgres' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->post_ok('/sdtp/v1/config/nginx/ca')
  ->status_is(401);

$t->post_ok('/sdtp/v1/config/nginx/ca' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->post_ok('/sdtp/v1/config/nginx/ca' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

$t->post_ok('/sdtp/v1/config/nginx/tls')
  ->status_is(401);

$t->post_ok('/sdtp/v1/config/nginx/tls' => { 'Cert-UID' => 'provider' })
  ->status_is(403);

$t->post_ok('/sdtp/v1/config/nginx/tls' => { 'Cert-UID' => 'subscriber' })
  ->status_is(403);

#
# Get Configuration
#

$t->get_ok('/sdtp/v1/config' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->json_is(
    {
      "allowUnauthenticated" => 0,
      "cleanup"              => 86400,
      "database"             => "sqlite",
      "enablePublic"         => 1,
      "expiration"           => 15638400,
      "maxFiles"             => 10000
    }
  );

#
# Change config settings
#

$t->put_ok('/sdtp/v1/config/maxFiles/100' => { 'Cert-UID' => 'admin' })
  ->status_is(200);

$t->put_ok('/sdtp/v1/config/expiration/100' => { 'Cert-UID' => 'admin' })
  ->status_is(200);

$t->put_ok('/sdtp/v1/config/cleanup/100' => { 'Cert-UID' => 'admin' })
  ->status_is(200);

#
# Check updated config settings
#
$t->get_ok('/sdtp/v1/config' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->json_is(
    {
      "allowUnauthenticated" => 0,
      "cleanup"              => 100,
      "database"             => "sqlite",
      "enablePublic"         => 1,
      "expiration"           => 100,
      "maxFiles"             => 100
    }
  );

#
# Start new instance and make sure configurations have survived restart
#
my $t2 = Test::Mojo->new;
$t2->get_ok('/sdtp/v1/config' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->json_is(
    {
      "allowUnauthenticated" => 0,
      "cleanup"              => 100,
      "database"             => "sqlite",
      "enablePublic"         => 1,
      "expiration"           => 100,
      "maxFiles"             => 100
    }
  );

done_testing();
