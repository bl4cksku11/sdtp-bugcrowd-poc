use Test::More;
use Test::Mojo;
use FindBin;

require "$FindBin::Bin/../bin/startup.pl";

my $t = Test::Mojo->new;

#
# Get default file list
#
$t->get_ok('/sdtp/v1/files' => { 'Cert-UID' => 'admin'})
  ->status_is(200)
  ->header_like('SDTP-TransactionID' => qr /.+/)
  ->json_is(
    [
      {
        "checksum"   => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "entry_time" => "2020-06-29 16:36:25",
        "extra"      => undef,
        "fid"        => 1,
        "filename"   => "file1",
        "filesize"   => 0,
        "location"   => "https://some/site"
      },
      {
        "checksum"   => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "entry_time" => "2020-06-29 16:36:25",
        "extra"      => undef,
        "fid"        => 2,
        "filename"   => "file2",
        "filesize"   => 0,
        "location"   => "https://other/site"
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
        "checksum"   => "md5:d41d8cd98f00b204e9800998ecf8427e",
        "entry_time" => "2020-06-29 16:36:25",
        "extra"      => undef,
        "fid"        => 1,
        "filename"   => "file1",
        "filesize"   => 0,
        "location"   => "https://some/site"
      }
    ]
  );
done_testing();
