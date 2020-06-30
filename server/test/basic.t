use Test::More;
use Test::Mojo;
use FindBin;

require "$FindBin::Bin/../bin/startup.pl";

my $t = Test::Mojo->new;

#
# Make sure service runs
#
$t->get_ok('/sdtp/v1/')
  ->status_is(200)
  ->json_is('/status' => 'running')
  ->header_like('SDTP-TransactionID' => qr /.*/);

#
# Make sure unauthenticated access is denied
#
$t->get_ok('/sdtp/v1/files')
  ->status_is(403)
  ->header_like('SDTP-TransactionID' => qr /.*/);

done_testing();
