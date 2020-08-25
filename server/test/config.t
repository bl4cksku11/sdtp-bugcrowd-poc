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

done_testing();
