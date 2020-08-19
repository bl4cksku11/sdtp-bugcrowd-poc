use Test::More;
use Test::Mojo;
use FindBin;

#require "$FindBin::Bin/../bin/startup.pl";

my $t = Test::Mojo->new(Mojo::File->new("$FindBin::Bin/../bin/startup.pl"), { expire => '5 seconds' });
#my $t = Test::Mojo->new({expire => '5 seconds'});

#
# Load Test Data
#
$t->app->pg->migrations->from_file($FindBin::Bin . '/../../db/test/schema.sql')->migrate();

#
# Make sure default file list is ok first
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
# Sleep long enough to ensure cleanup runs and then check there are no files
#
sleep(7);
$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin'})
  ->status_is(404)
  ->header_like('SDTP-TransactionID' => qr /.+/);

done_testing();
