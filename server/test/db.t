use Test::More;
use Test::Mojo;
use FindBin;

require "$FindBin::Bin/../bin/startup.pl";

#
# Start up Mojo so it performs a DB migration
#
my $t = Test::Mojo->new;

$t->get_ok('/');

done_testing();
