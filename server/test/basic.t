use Test::More;
use Test::Mojo;
use FindBin;

require "$FindBin::Bin/../bin/startup.pl";

my $t = Test::Mojo->new;

#
# Make sure service runs
#
$t->get_ok('/sdtp/v1/' => { 'Cert-UID' => 'admin' })
  ->status_is(200)
  ->json_is('/status' => 'running')
  ->header_like('SDTP-TransactionID' => qr /.*/);

#
# Make sure unauthenticated access is denied
#
$t->get_ok('/sdtp/v1/files')
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->get_ok('/sdtp/v1/files/1')
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->delete_ok('/sdtp/v1/files/1')
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->delete_ok('/sdtp/v1/files/1-1')
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->put_ok('/sdtp/v1/files')
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->get_ok('/sdtp/v1/accounts')
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->delete_ok('/sdtp/v1/accounts' => form => { username => 'admin' })
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->put_ok('/sdtp/v1/accounts' => form => { username => 'admin' })
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->get_ok('/sdtp/v1/subscriptions' => form => { username => 'admin' })
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->delete_ok('/sdtp/v1/subscriptions/87462a7e-0474-4dfe-b31c-d0596670e0d3')
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->put_ok('/sdtp/v1/subscriptions' => form => { username => 'admin' })
  ->status_is(401)
  ->header_like('SDTP-TransactionID' => qr /.*/);

#
# Make sure invalid paths are 404
#

$t->get_ok('/sdtp/v1/files/a')
  ->status_is(404)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->get_ok('/sdtp/v1/files/1-blah')
  ->status_is(404)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->get_ok('/sdtp/v1/files/1:1')
  ->status_is(404)
  ->header_like('SDTP-TransactionID' => qr /.*/);

$t->delete_ok('/sdtp/v1/subscriptions/blah')
  ->status_is(404)
  ->header_like('SDTP-TransactionID' => qr /.*/);

done_testing();
