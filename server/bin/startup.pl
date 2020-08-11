#!/usr/bin/env perl

use Mojolicious::Lite -signatures;
use Mojo::Pg;
use Mojo::SQLite;
use Mojo::JSON qw(decode_json);
use Mojo::IOLoop;
use Time::ParseDate;
use UUID::Tiny ':std';
use FindBin;

#
# Helper functions for logging with request ID
#
helper logDebug => sub ($c, $message) { $c->app->log->debug('[' . $c->stash('requestID') . '] ' . $message) };
helper logInfo  => sub ($c, $message) { $c->app->log->info ('[' . $c->stash('requestID') . '] ' . $message) };
helper logError => sub ($c, $message) { $c->app->log->error('[' . $c->stash('requestID') . '] ' . $message) };

#
# Helper functions for accessing DB
#
sub dbSource {
  if(defined($ENV{POSTGRES_PASSWORD}) || defined($ENV{POSTGRES_USER}) || defined($ENV{POSTGRES_HOST}) || defined($ENV{POSTGRES_DB})) {
    my $password = $ENV{POSTGRES_PASSWORD} // 'postgres';
    my $user     = $ENV{POSTGRES_USER}     // 'postgres';
    my $host     = $ENV{POSTGRES_HOST}     // 'database';
    my $db       = $ENV{POSTGRES_DB}       // 'postgres';
    return ['postgres', 'postgresql://' . $user . ':' . $password . '@' .  $host  . '/' . $db];
  } else {
    return ['sqlite', 'sqlite:sqlite.db'];
  }
}

if(dbSource()->[0] eq 'sqlite') {
  helper pg => sub ($c) {
    state $pg = eval {
      my $blah = Mojo::SQLite->new(dbSource()->[1]);
      $blah->on(connection => sub { $_[1]->do('PRAGMA foreign_keys = ON') });
      $blah;
    };
  };
}elsif(dbSource()->[0] eq 'postgres') {
  helper pg => sub ($c) { state $pg = Mojo::Pg->new(dbSource()->[1]) };
};

#
# Global configuration parameters with defaults and overrides via environment variables
#
my $MAXFILES   = $ENV{'SDTP_MAXFILES'}                     // 10000;
my $EXPIRETIME = parsedate($ENV{'SDTP_EXPIRE'}, NOW => 0)  // 15638400;
my $CLEANUP    = parsedate($ENV{'SDTP_CLEANUP'}, NOW => 0) // 86400;

#
# Helper functions for getting file listings and tags associated with a file
#
helper fileTags => sub($c, $file) {
  # Given a hash representing the file table. Add all its tags as a hash to $file
  $c->logDebug('Obtaining tags for ' . $file->{fileid});

  my $db = $c->pg->db;
  eval {
    my $results = $db->query('select tag from filetags where fid = ?', $file->{fileid});
    while(my $next = $results->hash){
      if($next->{tag} =~ /^(.+)=(.+)$/){
        $file->{tags}->{$1} = $2;
      }
    }
   $c->logDebug('File ' . $file->{fileid} . ' has ' . scalar(keys %{$file->{tags}}) . ' tags');
  };
  if($@) {
    $c->logError('Failed to get tags for ' . $file->{fileid} . ': ' . $@);
  }
};

helper fileList => sub($c, $username, $maxFiles, $firstFile, $tags) {
  # Implement division operator from example at https://studytonight.com/dbms/division-operator.php
  # First we get all subscribed files
  # Then we create a cross product with tags limited by user request (or null if no limits by user)
  # Then we find all files that don't have the required tags
  # Finally we find all files that are not in the list of files missing required tags
  $c->logDebug('Getting list of files for ' . $username . ' with ' . scalar(@{$tags}) . ' tags: ' . join(' ', @{$tags}));
  my @tagLimit = ( 'select null as tag' ); # default if no tag limits are specified

  # For each tag create 'select ? as tag' string and then join them together with ' union all '
  # End result is 'select ? as tag union all select ? as tag ...'
  for(my $counter = 0; $counter < scalar(@{$tags}); $counter++){
    $tagLimit[$counter] = 'select ? as tag';
  }
  my $tagLimitQuery = join(' union all ', @tagLimit);

  $c->logDebug('Tag limit is "' . $tagLimitQuery . '"');

  my $query = qq{
    select fid as fileid, name, checksum, size, expires, extra from file where fid in (
      select fid from subfiles, account where subfiles.uid = account.uid and account.username = ? and fid not in (
        select * from (
          select distinct(fid) from (
            select fid, tag from (
              select fid from subfiles, account where account.username = ? and subfiles.uid = account.uid
            ), ($tagLimitQuery)
          ) as files_and_tags where not exists (
            select fid, tag from filetags where files_and_tags.fid = filetags.fid and (files_and_tags.tag is null or files_and_tags.tag = filetags.tag)
          )
        ) as exclude_file where exclude_file.fid = subfiles.fid
      ) and subfiles.fid > ? order by subfiles.fid limit ?
    )
  };
  my @queryParameters = ($username, $username);
  push(@queryParameters, @{$tags});
  push(@queryParameters, $firstFile);
  push(@queryParameters, $maxFiles);

  $c->logDebug('Final query is "' . $query . '" with params ' . join(',', @queryParameters));

  my $fileList = [];
  eval {
    my $db = $c->pg->db;
    my $results = $db->query($query, @queryParameters);
    while(my $next = $results->hash) {
      $c->fileTags($next);
      push(@{$fileList}, $next);
    }
    $c->logInfo('Returning ' . scalar(@{$fileList}) . ' results');
  };
  if($@){
    $c->logError('Error performing DB Query: ' . $@);
  }
  return $fileList;
};

#
# Main SDTP protocol endpoints
#
my $all = under '/sdtp/v1' => sub ($c) {
  $c->stash(requestID => $c->req->headers->header('Request-ID') // $c->req->request_id); # Set to Request ID set by upstream or Mojo internal one if no upstream
  $c->stash(username => $c->req->headers->header('Cert-UID'));
  $c->res->headers->add('SDTP-TransactionID', $c->stash('requestID'));
  if (defined($c->stash('username'))){
    $c->logInfo('User Authentication set to ' . $c->stash('username'));
    return 1;
  }
  $c->logInfo('Unauthenticated user. Blocking');
  $c->render(text => '', status => 401);
  return undef;
};

$all->get('/' => sub ($c) {
  return $c->render(json => { status => 'running' });
});

$all->get('/files' => sub ($c) {
  my $args = $c->req->url->query->to_hash;

  my $maxFiles = delete %$args{maxfiles} // $MAXFILES;
  $maxFiles = ($maxFiles, $MAXFILES)[$maxFiles > $MAXFILES]; # Min

  my $startFileID = delete %$args{startfileid} // 0;

  my $tags = [ map { "$_=$args->{$_}" } keys %$args ];

  my $fileList = $c->fileList($c->stash('username'), $maxFiles, $startFileID, $tags);

  if(scalar(@{$fileList}) > 0){
    $c->logInfo('Returning ' . scalar(@{$fileList}) . ' results');
    return $c->render(json => $fileList);
  } else {
    $c->logError('Error performing DB Query: ' . $@);
    return $c->render(text => '', status => 404);
  }
});

$all->get('/files/:fileid' => [ fileid => qr/\d+/ ] => sub ($c) {
  my $db = $c->pg->db;
  my $location;
  eval {
    my $query = qq{
      select location from subfiles, file, account
      where subfiles.fid = file.fid and subfiles.uid = account.uid and account.username = ? and subfiles.fid = ?
    };
    $location = $db->query($query, $c->stash('username'), $c->param('fileid'))->text();
    chomp($location);
  };
  if($@) {
    $c->logError('Error querying file for ' . $c->stash('username') . ' with fid ' . $c->param('fileid') . ': ' . $@);
    return $c->render(text => '', status => 404);
  }

  if(!$location) {
    $c->logInfo('Found no location for ' . $c->param('fileid') . ' for ' . $c->stash('username'));
    return $c->render(text => '', status => 404);
  }

  if('file:///' eq substr($location, 0, 8)){
    $c->res->headers->add('X-Accel-Redirect', substr($location, 7));
    return $c->render(200);
  }

  $c->redirect_to($location);
});

$all->delete('/files/:fileid' => [ fileid => qr/\d+(?:-\d+)?/ ] => sub ($c) {
  my $db = $c->pg->db;

  my $startFileID = $c->param('fileid');
  my $stopFileID  = $c->param('fileid');

  if($c->param('fileid') =~ /(\d+)-(\d+)/) {
    $startFileID = $1;
    $stopFileID  = $2;
  }

  my $query = qq{
    delete from subfiles
    where subfiles.uid in (select uid from account where username = ?) and subfiles.fid between ? and ?
  };
  eval {
    $c->logDebug('Query is "' . $query . '" with parameters ' . $c->stash('username') . ',' . $startFileID . ', ' . $stopFileID);
    $db->query($query, $c->stash('username'), $startFileID, $stopFileID);
  };
  if($@) {
    $c->logError('Error acknowleding subscriptions for ' . $c->stash('username') . ' for files between ' . $startFileID . ' and ' . $stopFileID);
    return $c->render(404);
  }

  $c->render(text => '', status => 204);
});

$all->put('/files' => sub ($c) {
  my $db = $c->pg->db;

  my $result;
  eval{
    $result = $db->select('account', 'count(*)', { username => $c->stash('username'), role => [ 'provider', 'admin' ] } );
  };
  if($@){
    $c->logError('Unable to find user ' . $c->stash('username') . ': ' . $@);
    return $c->render(text => '', status => 403);
  }

  if($result->text != 1){
    $c->logInfo('User ' . $c->stash('username') . ' does not exist or does not have proper privileges. ' . $result->rows . ' rows were returned');
    return $c->render(text => '', status => 403);
  }

  my $json;
  eval{
    $json = decode_json($c->req->body);
    defined($json->{files}) or die 'Invalid JSON';
  };
  if($@){
    $c->logError('Unable to parse JSON (body follows): ' . $@);
    $c->logError($c->req->body);
    return $c->render(text => '', status => 400);
  }
  eval{
    my $tx = $db->begin;
    for my $file (@{$json->{files}}){
      $c->logDebug('Working on file ' . $file->{name});
      delete($file->{fid});
      my $fileTags = $file->{tags};
      delete($file->{tags});
      $file->{expires} = time() + $EXPIRETIME unless $file->{expires};
      $db->insert('file', $file);
      my $fid = $db->select('file', 'fid', $file)->text();
      chomp($fid);
      for my $key (keys(%{$fileTags})){
        $db->insert('filetags', { 'fid' => $fid, tag => $key . '=' . $fileTags->{$key} });
      }

      # Implement division operator similar to example at https://studytonight.com/dbms/division-operator.php
      # This is similar to the above division operator but simpler
      # First list all tags in this file as a single column table
      # Next select all subscription IDs which have tags not listed in the above table
      # Next select all subscription IDs not in the above list of subscriptions
      # Finally insert the fileID for this file with the uid from the above subscriptions into subfiles table

      # For each tag in file create 'select ? as tag' and then join them together with ' union all '
      # End result is 'select ? as tag  union all select ? as tag ...' for each tag + 1
      my @tagLimit = ( 'select ? as tag' );
      my @queryParameters = ( $fid, '' );
      for my $key (keys(%{$fileTags})){
        push(@tagLimit, 'select ? as tag ');
        push(@queryParameters, $key . '=' . $fileTags->{$key});
      }
      my $tagLimitQuery = join(' union all ', @tagLimit);

      $c->logDebug('Tag limit is "' . $tagLimitQuery . '"');
      $c->logDebug('Query parameters are "' . join(',', @queryParameters) . '"');

      my $query = qq{
        insert into subfiles
          select uid, ? as fid from subscription where sid not in (
            select sid from subscription where tag not in (
              $tagLimitQuery
            )
          )
      };

      $db->query($query, @queryParameters)->finish;
    }
    $tx->commit;
  };
  if($@){
    $c->logError('Unable to add files to system (body follows): ' . $@);
    $c->logError($c->req->body);
    return $c->render(text => '' , status => 400);
  }

  $c->render(text => '', status => 204);
});

my $admin = $all->under('/' => sub ($c){
  $c->logDebug('Checking if ' . $c->stash('username') . ' is allowed access to admin interface.');
  my $result;
  eval{
    $result = $c->pg->db->select('account', 'count(*)', { username => $c->stash('username'), role => 'admin' } );
  };
  if($@){
    $c->logError('Unable to find user ' . $c->stash('username') . ': '. $@);
    $c->render(text => '', status => 403);
    return undef;
  }

  if($result->text != 1){
    $c->logInfo('User ' . $c->stash('username') . ' is not an admin');
    $c->render(text => '', status => 403);
    return undef;
  }

  $c->logInfo('User ' . $c->stash('username') . ' authenticated as an admin');
  return 1;
});

$admin->get('/accounts' => sub ($c) {
  eval{
    my $result = $c->pg->db->select('account', [ 'username', 'role' ])->hashes();
    return $c->render(json => $result->to_array(), status => 200);
  };
  if($@){
    $c->logError('Error getting list of accounts: ' . $@);
    return $c->render(text => '', status => 400);
  }
});

$admin->delete('/accounts/:username' => sub ($c){
  eval{
    $c->pg->db->delete('account', { username => $c->param('username') });
    return $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error deleting ' . $c->param('username') . ' as requested by ' . $c->stash('username') . ': ' . $@);
    return $c->render(text => '', status => 400);
  }
});

$admin->put('/accounts/:username' => sub ($c){
  eval{
    $c->pg->db->insert('account', { username => $c->param('username'), role => $c->req->param('role') });
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error creating account ' . $c->param('username') . ' with role ' . $c->req->param('role') . ': ' . $@);
    $c->render(text => '', status => 400);
  }
});

$admin->get('/accounts/:username/subscriptions' => sub ($c){
  eval{
    my $result = $c->pg->db->select( [ 'account', 'subscription' ],
                                     [ 'tag', 'sid' ],
                                     {
                                       'account.username' => $c->param('username'),
                                       'account.uid' =>  { -ident => 'subscription.uid' }
                                     }
                                   );
    my %subscriptions;
    while(my $next = $result->hash){
      if($next->{tag} eq ""){
        $subscriptions{$next->{sid}}->{""} = "";
      }
      else{
        my ($key,$value) = $next->{tag} =~ /(.*)=(.*)/;
        $subscriptions{$next->{sid}}->{$key} = $value;
      }
    }
    return $c->render(json => \%subscriptions, status => 200);
  };
  if($@){
    $c->logError('Error getting subscriptions for account ' . $c->param('username') . ': ' . $@);
    return $c->render(text => '', status => 400);
  }
});

$admin->delete('/accounts/:username/subscriptions/:sid' => [ sid => qr/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}/ ] => sub ($c){
  eval{
    $c->pg->db->delete('subscription', { sid => $c->param('sid') });
    return $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error deleting subscription ' . $c->param('sid') . ': ' . $@);
    return $c->render(text => '', status => 400);
  }
});

$admin->put('/accounts/:username/subscriptions' => sub ($c) {
  eval{
    my $db = $c->pg->db;
    my $uid = $db->select('account', ['uid'], { username => $c->param('username') })->text;
    chomp($uid);
    print Dumper($uid);
    my $tx = $db->begin;
    my $sid = uuid_to_string(create_uuid(UUID_V4));
    my $tags = $c->req->params->to_hash;
    for my $key (keys(%{$tags})){
      $db->insert('subscription', { uid => $uid, sid => $sid, tag => $key . '=' . $tags->{$key} });
    }
    $tx->commit();
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error adding subscriptions for ' . $c->param('username') . ': ' . $@);
    $c->render(text => '', status => 400);
  }
});


#
# Initialization tasks
#
app->log->info('Performing startup Checks...');
{
  my $db;
  if(dbSource()->[0] eq 'sqlite'){
    $db = Mojo::SQLite->new(dbSource()->[1]);
    $db->migrations->from_file($FindBin::Bin . '/../../db/sqlite/schema.sql');
  }elsif(dbSource()->[0] eq 'postgres') {
    $db = Mojo::Pg->new(dbSource()->[1]);
    $db->migrations->from_file($FindBin::Bin . '/../../db/postgres/schema.sql');
  }
  die 'Unable to connect to database' unless $db->db->ping;
  app->log->info('Database connection established');
  app->log->info('Current Migration is ' . $db->migrations->active);
  app->log->info('Latest Migration is ' . $db->migrations->latest);
  app->log->info('Performing migration (if any)');
  eval{
    $db->migrations->migrate();
  };
  if($@){
    app->log->error('Failed to migrate: ' . $@);
    die;
  }
  app->log->info('Current Migration is ' . $db->migrations->active);
}

app->log->info('Registering cleanup task (' . $CLEANUP . ' seconds)...');
Mojo::IOLoop->recurring($CLEANUP => sub {
  app->log->info('Cleaning up all files before ' . time());
  my $db = app->pg->db;
  $db->delete('file', { expires => { '<', time() } } );
});

app->start;

__DATA__

@@ not_found.html.ep

# This line is to force empty not_found template above it
