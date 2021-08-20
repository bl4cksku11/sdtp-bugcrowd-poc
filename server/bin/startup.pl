#!/usr/bin/env perl

use Mojolicious::Lite -signatures;
use Mojo::Pg;
use Mojo::SQLite;
use Mojo::JSON qw(decode_json encode_json);
use Mojo::IOLoop;
use Date::Parse;
use Time::Seconds;
use DateTime;
use UUID::Tiny ':std';
use FindBin;
use MIME::Base64 qw(decode_base64url);

umask(0027);

plugin 'Config' => { file => $FindBin::Bin . '/../conf/sdtp.conf',
                     default => {
                       maxFiles => 10000,
                       expiration => 15552000,
                       registerExpiration => 604800,
                       cleanup => 86400,
                       enablePublic => 1,
                       allowUnauthenticated => 0
                     }
                   };

#
# Helper functions for logging with request ID
#
helper logDebug => sub ($c, $message) { $c->app->log->debug('[' . $c->stash('requestID') . '] ' . $message) };
helper logInfo  => sub ($c, $message) { $c->app->log->info ('[' . $c->stash('requestID') . '] ' . $message) };
helper logWarn  => sub ($c, $message) { $c->app->log->warn ('[' . $c->stash('requestID') . '] ' . $message) };
helper logError => sub ($c, $message) { $c->app->log->error('[' . $c->stash('requestID') . '] ' . $message) };

#
# Helper functions for accessing DB
#
sub defineDB {
  if(defined(app->config('database'))){
    if(app->config('database') eq 'sqlite'){
      helper pg => sub ($c) { state $pg = Mojo::SQLite->new($FindBin::Bin . '/../../database/sqlite.db') };
      return 1;
    }elsif(app->config('database') eq 'postgres'){
      helper pg => sub ($c) {
        state $pg = Mojo::Pg->new('postgresql://' . $c->config('postgresConnect'));
        eval{
          $pg->db->ping();
        };
        if($@){
          $pg->from_string('postgresql://' . $c->config('postgresConnect'));
        }
        $pg;
      };
      return 1;
    }
  }
  return 0;
}


#
# Helper function write configuration back to disk for persistence
#
helper writeConfig => sub ($c) {
  open(FH, '>', $FindBin::Bin . '/../conf/sdtp.conf') or die $!;
  $Data::Dumper::Terse = 1;
  print FH $c->dumper($c->config);
  close(FH);
};

#
# Helper function to manage NGINX configurations and reloads
#
helper reloadNGINX => sub ($c) {
  if(-e '/nginx/client_ca.pem' && -e '/nginx/cert.pem' && -e '/nginx/key.pem'){
    $c->logInfo('All certificates found. Loading production configuration and reloading nginx');
    my $file = Mojo::File->new('/nginx/sdtp.conf');
    $file->spurt($c->render_to_string('nginx_configured'));
    my $pidFile = Mojo::File->new('/nginx/nginx.pid');
    my $pid = $pidFile->slurp();
    chomp($pid);
    kill 'HUP', $pid;
  }else{
    $c->logInfo('Not all certificates found. Not reloading nginx');
  }
};

#
# Get configuration or populate with defaults
#
app->hook(before_server_start => sub ($server, $app) {
  $app->log->info('Checking configuration...');
  $app->log->info('Max file listings:   ' . $app->config('maxFiles'));
  $app->log->info('File expiration (s): ' . Time::Seconds->new($app->config('expiration'))->pretty);
  $app->log->info('File Cleanup (s):    ' . Time::Seconds->new($app->config('cleanup'))->pretty);
  $app->log->info('Configuration check complete');
  defineDB();
});

#
# Check DB or disable API until configured
#
app->hook(before_server_start => sub ($server, $app) {
  if(!defined($app->config('database'))){
    $app->log->warn('Database not configured. Disabling public interface and allowing unauthenticated configuration');
    $app->log->warn('Please initialize SDTP immediately');
    $app->config({ enablePublic => 0 });
    $app->config({ allowUnauthenticated => 1 });
    return;
  }
});

#
# Migrate DB schema if configured and behind
#
app->hook(before_server_start => sub ($server, $app) {
  if(defined($app->config('database'))){
    $app->log->info('Checking Database');
    my $pg = $app->pg;
    if($app->config('database') eq 'sqlite'){
      $pg->migrations->from_file($FindBin::Bin . '/../../db/sqlite/schema.sql');
    } elsif ($app->config('database') eq 'postgres'){
      $pg->migrations->from_file($FindBin::Bin . '/../../db/postgres/schema.sql');
    }
    if($pg->db->ping){
      $app->log->info('Database connection verified');
    } else {
      $app->log->warn('Unable to connect to database');
    }
    my $curMigration = $pg->migrations->active;
    my $newMigration = $pg->migrations->latest;
    app->log->info('Current DB version: ' . $curMigration);
    app->log->info('Latest DB version:  ' . $newMigration);
    if($curMigration < $newMigration) {
      app->log->info('Attempting DB upgrade');
      eval{
        $pg->migrations->migrate();
      };
      if($@){
        app->log->error('Failed to migrate: ' . $@);
        die;
      }
      app->log->info('DB version after upgrade: ' . $pg->migrations->active);
    }
  }
});

#
# Setup Database cleanup
#
app->hook(before_server_start =>sub ($server, $app) {
  $app->log->info('Registering up cleanup task...');
  Mojo::IOLoop->recurring($app->config('cleanup') => sub {
    if(defined($app->config('database'))){
      $app->log->info('Cleaning up all files before ' . time());
      eval{
        my $db = $app->pg->db;
        $db->delete('file', { expires => { '<', time() } } );
        $db->delete('pending_accounts', { expire_time => { '<', time() } } );
      };
      if($@){
        $app->log->error('Failed to delete old files: ' . $@);
      }
    }
  });
});

#
# Setup Config reload
#
app->hook(before_server_start => sub ($server, $app) {
  $app->log->info('Registering reload task...');
  Mojo::IOLoop->recurring(10 => sub ($loop) {
    plugin 'Config' => { file => $FindBin::Bin . '/../conf/sdtp.conf',
                         default => {
                           maxFiles => 10000,
                           expiration => 15552000,
                           cleanup => 86400
                         }
                       };
    if($app->config('enablePublic') == 0) {
      if(defineDB()){
        $app->log->info('DB information defined. Enabling public interface.');
        $app->config({ enablePublic => 1 });
        $app->writeConfig();
      }else{
        $app->log->debug('No DB defined. Leaving public interface inaccessible');
      }
    }
    if($app->config('allowUnauthenticated') == 1){
      if(defineDB()){
        $app->log->debug('Database defined. Checking if admin account(s) exist');
        my $result = $app->pg->db->select('account', 'count(*)', { role => 'admin' })->text;
        chomp($result);
        if($result >= 1){
          $app->log->debug('At least one admin account exists. Checking if certs exist');
          if(-e '/nginx/cert.pem' && -e '/nginx/key.pem' && -e '/nginx/client_ca.pem'){
            $app->log->info('Certs exist. At least one admin account exists. Disabling unauthenticated access');
            $app->config({ allowUnauthenticated => 0 });
            $app->writeConfig();
          }
        }else{
          $app->log->debug('No admin accounts. Keeping settings as is');
        }
      }else{
        $app->log->debug('DB still not configured. Leaving unauthenticated enabled');
      }
    }
  });
});


#
# Load default NGINX configuration if none exist yet
#
app->hook(before_server_start => sub ($server, $app) {
  if(! -e '/nginx/sdtp.conf'){
    $app->log->info('No nginx configuration found. Loading default configuration');
    my $file = Mojo::File->new('/nginx/sdtp.conf');
    $file->spurt($app->build_controller->render_to_string('nginx_unconfigured'));
  }else{
    $app->log->info('Found nginx configuration. Not loading default');
  }
});

app->hook(before_routes => sub ($c) {
  $c->stash(requestID => $c->req->headers->header('Request-ID') // $c->req->request_id); # Set to Request ID set by upstream or Mojo internal one if no upstream
});

app->hook(after_render => sub ($c, $output, $forward) {
  $c->res->headers->add('SDTP-TransactionID', $c->stash('requestID'));
});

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
            ) as first_alias, ($tagLimitQuery) as second_alias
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
      $next->{expires} = DateTime->from_epoch(epoch => $next->{expires})->ymd('-');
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
# ALL SDTP protocol endpoints
#
my $all = app->routes->under('/sdtp/v1' => sub ($c) {
  $c->stash(username => $c->req->headers->header('Cert-UID'));
  return 1;
});

my $auth = $all->under('/' => sub ($c) {
  if(defined($c->stash('username'))){
    $c->logInfo('User Authentication set to ' . $c->stash('username'));
    return 1;
  }
  if($c->config('allowUnauthenticated')){
    $c->logInfo('WARNING: System *NOT* configured. Allowing unauthenticated access');
    return 1;
  }
  $c->render(text => '', status => 401);
  return undef;
});

#
# Public SDTP endpoints
#

my $public = $auth->under('/' => sub ($c) {
  if($c->config('enablePublic')){
    return 1;
  }
  $c->render(text => '', status => 404);
  return undef;
});

$public->get('/' => sub ($c) {
  my $db = $c->pg->db;
  my $status = {
    server => 'running'
  };
  eval{
    $db->ping();
    $status->{db} = 'running';
  };
  if($@){
    $status->{db} = 'down';
  }
  return $c->render(json => $status);
});

$public->get('/files' => sub ($c) {
  my $args = $c->req->url->query->to_hash;

  my $maxFiles = delete %$args{maxfiles} // $c->config('maxFiles');
  $maxFiles = ($maxFiles, $c->config('maxFiles'))[$maxFiles > $c->config('maxFiles')]; # Min

  my $startFileID = delete %$args{startfileid} // 0;

  my $tags = [ map { "$_=$args->{$_}" } keys %$args ];

  my $fileList = $c->fileList($c->stash('username'), $maxFiles, $startFileID, $tags);

  for my $file (@{$fileList}) {
    $file->{extra} = decode_json($file->{extra}) if defined($file->{extra});
    delete($file->{extra}) if not defined($file->{extra});
  }

  if(scalar(@{$fileList}) > 0){
    $c->logInfo('Returning ' . scalar(@{$fileList}) . ' results');
    return $c->render(json => $fileList);
  } else {
    $c->logError('Error performing DB Query: ' . $@);
    return $c->render(text => '', status => 404);
  }
});

$public->get('/files/:fileid' => [ fileid => qr/\d+/ ] => sub ($c) {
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

$public->delete('/files/:fileid' => [ fileid => qr/\d+(?:-\d+)?/ ] => sub ($c) {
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

$public->put('/files' => sub ($c) {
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
      if(defined($file->{expires})){
        $c->logDebug('Expiration before: ' . $file->{expires} . ' for ' . $file->{name});
        if($file->{expires} !~ /^\d+$/){
          $file->{expires} = str2time($file->{expires});
        }
        $c->logDebug('Expiration after: ' . $file->{expires} . ' for ' . $file->{name});
      } else {
        $c->logDebug('Using default expiration for ' . $file->{name});
        $file->{expires} = time() + $c->config('expiration');
      }
      if(defined($file->{extra})) {
        $file->{extra} = encode_json($file->{extra});
      }
      my $fid = $db->insert('file', $file, { returning => 'fid' })->text;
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

#
# Registration endpoint
#
$all->put('/register' => sub ($c) {
  my $db = $c->pg->db;
  eval{
    $db->insert('pending_accounts',
      { create_time => time(), expire_time => time() + $c->config('registerExpiration'), username => $c->stash('username') },
      { on_conflict => undef }
    );
  };
  if($@){
    $c->logError('Unable to register account: '. $@);
    return $c->render(text => '', status => 503);
  }
  $c->render(text => '', status => 204);
});

#
# Provider Interface Endpoints
#
my $provider = $auth->under('/' => sub($c){
  # Bypass authorization if not configured
  if($c->config('allowUnauthenticated')) {
    return 1;
  }
  # Check authorization
  $c->logDebug('Checking if ' . $c->stash('username') . ' is allowed access to provider interface.');
  my $result;
  my $matches;
  eval{
    $result = $c->pg->db->select('account', 'role', { username => $c->stash('username'), role => [ 'provider', 'admin' ] } );
    $matches = $result->arrays();
  };
  if($@){
    $c->logError('Unable to find user ' . $c->stash('username') . ': '. $@);
    $c->render(text => '', status => 403);
    return undef;
  }

  if(@{$matches} != 1){
    $c->logInfo('User ' . $c->stash('username') . ' is not a provider');
    $c->render(text => '', status => 403);
    return undef;
  }

  $c->stash(role => $matches->[0]->[0]);

  $c->logInfo('User ' . $c->stash('username') . ' authenticated as a ' . $c->stash('role'));
  return 1;
});

$provider->get('/register' => sub ($c) {
  eval{
    my $result = $c->pg->db->select('pending_accounts', [ 'uid', 'username' ], undef, { -asc => 'username' } )->hashes();
    return $c->render(json => $result->to_array(), status => 200);
  };
  if($@){
    $c->logError('Error getting list of pending accounts: ' . $@);
    return $c->render(text => '', status => 400);
  };
});

$provider->delete('/register/:uid'  => [ uid => qr/\d+/ ] => sub ($c) {
  eval{
    $c->pg->db->delete('pending_accounts', { uid => $c->param('uid') });
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error deleting ' . $c->param('uid') . ': ' .$@);
    return $c->render(text => '', status => 400);
  }
});

$provider->get('/accounts' => sub ($c) {
  eval{
    my $result = $c->pg->db->select('account', [ 'uid', 'username', 'role' ])->hashes();
    return $c->render(json => $result->to_array(), status => 200);
  };
  if($@){
    $c->logError('Error getting list of accounts: ' . $@);
    return $c->render(text => '', status => 500);
  }
});

$provider->delete('/accounts/:uid' => [ uid => qr/\d+/ ] => sub ($c){
  eval{
    if($c->stash('role') eq 'provider'){
      if($c->pg->db->delete('account', { uid => $c->param('uid'), role => 'subscriber' })->rows() == 0){
        # Ugly but assuming that if nothing was deleted it's because role wasn't subscriber rather than uid doesn't exist
        return $c->render(text => '', status => 403);
      }
    }
    else{
      $c->pg->db->delete('account', { uid => $c->param('uid') });
    }
    $c->logInfo('User ' . $c->param('uid') . ' deleted');
    return $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error deleting ' . $c->param('uid') . ': ' . $@);
    return $c->render(text => '', status => 400);
  }
});

$provider->put('/accounts' => sub ($c){
  eval{
    if($c->stash('role') eq 'provider' && $c->req->param('role') ne 'subscriber'){
      $c->logError('Refusing to create ' . $c->req->param('username') . ' with role ' . $c->req->param('role') . ' as request comes from a provider');
      return $c->render(text => '', status => 403);
    }
    die 'Username not specified' unless defined($c->req->param('username'));
    $c->pg->db->insert('account', { username => $c->req->param('username'), role => $c->req->param('role') });
    $c->logInfo('User ' . $c->req->param('username') . ' with role ' . $c->req->param('role') . ' created');
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error creating account ' . $c->req->param('username') . ' with role ' . $c->req->param('role') . ': ' . $@);
    $c->render(text => '', status => 400);
  }
});

$provider->get('/accounts/:uid/subscriptions' => [ uid => qr/\d+/ ] => sub ($c){
  eval{
    my $result = $c->pg->db->select( [ 'subscription' ],
                                     [ 'tag', 'sid' ],
                                     { 'uid' => $c->param('uid') }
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
    $c->logError('Error getting subscriptions for account ' . $c->req->param('username') . ': ' . $@);
    return $c->render(text => '', status => 400);
  }
});

$provider->delete('/accounts/:uid/subscriptions/:sid' => [ uid => qr/\d+/, sid => qr/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}/ ] => sub ($c){
  eval{
    $c->pg->db->delete('subscription', { sid => $c->param('sid'), uid => $c->param('uid') });
    $c->logInfo('Subscription ' . $c->param('sid') . ' deleted');
    return $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error deleting subscription ' . $c->param('sid') . ' from ' . $c->param('uid') . ': ' . $@);
    return $c->render(text => '', status => 400);
  }
});

$provider->put('/accounts/:uid/subscriptions' => [ uid => qr/\d+/ ] => sub ($c) {
  eval{
    my $db = $c->pg->db;
    my $uid = $db->select('account', ['uid'], { username => $c->req->param('username') })->text;
    chomp($uid);
    my $tx = $db->begin;
    my $sid = uuid_to_string(create_uuid(UUID_V4));
    my $tags = $c->req->params->to_hash;
    delete($tags->{username});
    for my $key (keys(%{$tags})){
      $db->insert('subscription', { uid => $c->param('uid'), sid => $sid, tag => $key . '=' . $tags->{$key} });
    }
    $tx->commit();
    $c->logInfo('Subscription ' . $sid . ' created');
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Error adding subscriptions for ' . $c->req->param('username') . ': ' . $@);
    $c->render(text => '', status => 400);
  }
});

#
# Admin interface endpoints
#
my $admin = $auth->under('/' => sub ($c){
  # Bypass authorization if not configured
  if($c->config('allowUnauthenticated')) {
    return 1;
  }
  # Check authorization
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

$admin->get('/config' => sub ($c) {
  $c->render(json => $c->config, status => 200);
});

$admin->put('/config/maxFiles/:max' => [ maxFiles => qr/\d+/ ] => sub ($c) {
  $c->logInfo('Updating max file listings to ' . $c->stash('max'));
  eval{
    $c->config({ maxFiles => $c->stash('max') });
    $c->writeConfig();
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Failed to write maxFiles configuration: ' . $@);
    $c->render(text => '', status => 500);
  }
});

$admin->put('/config/expiration/:expiration' => [ expiration => qr/\d+/ ] => sub ($c) {
  $c->logInfo('Updating default file expiration to ' . $c->stash('expiration'));
  eval{
    $c->config({ expiration => $c->stash('expiration') });
    $c->writeConfig();
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Failed to write expiration configuration: ' . $@);
    $c->render(text => '', status => 500);
  }
});

$admin->put('/config/cleanup/:cleanup' => [ cleanup => qr/\d+/ ] => sub ($c) {
  $c->logInfo('Updating cleanup cycle to ' . $c->stash('cleanup'));
  eval{
    $c->config({ cleanup => $c->stash('cleanup') });
    $c->writeConfig();
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Failed to write cleanup configuration: ' . $@);
    $c->render(text => '', status => 500);
  }
});

$admin->put('/config/database/sqlite' => sub ($c) {
  $c->logInfo('Updating DB to sqlite');
  eval{
    $c->config({ database => 'sqlite' });
    defineDB();
    my $pg = $c->pg;
    die 'Unable to connect to database' unless $pg->db->ping;
    $pg->migrations->from_file($FindBin::Bin . '/../../db/sqlite/schema.sql');
    $c->logInfo('Current DB version: ' . $pg->migrations->active);
    $c->logInfo('Latest DB version:  ' . $pg->migrations->latest);
    $pg->migrations->migrate() unless $pg->migrations->active >= $pg->migrations->latest;
    $c->writeConfig();
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Failed to write SQLite configuration: ' . $@);
    $c->render(text => '', status => 500);
  }
});

$admin->put('/config/database/postgres' => sub ($c) {
  if(defined($c->req->params->param('connectString'))){
    $c->logInfo('Updating DB to Postgres');
    eval{
      $c->config({ postgresConnect => $c->req->params->param('connectString') });
      $c->config({ database => 'postgres' });
      defineDB();
      my $pg = $c->pg;
      die 'Unable to connect to database' unless $pg->db->ping;
      $pg->migrations->from_file($FindBin::Bin . '/../../db/postgres/schema.sql');
      $c->logInfo('Current DB version: ' . $pg->migrations->active);
      $c->logInfo('Latest DB version:  ' . $pg->migrations->latest);
      $pg->migrations->migrate() unless $pg->migrations->active >= $pg->migrations->latest;
      $c->writeConfig();
      $c->render(text => '', status=> 204);
    };
    if($@){
      $c->logError('Failed to write Postgres configuration: ' . $@);
      $c->render(text => '', status => 500);
    }
  } else {
    $c->logError('Refusing to DB to postgres. No connectString provided');
    $c->render(text => '', status => 400);
  }
});

$admin->post('/config/nginx/ca' => sub ($c) {
  $c->logInfo('Updating nginx accepted Client CA certificate');
  eval{
    unless(defined($c->req->upload('ca'))){
      $c->logError('No CA cert provided');
      return $c->render(text => '', status => 400);
    }
    $c->req->upload('ca')->move_to('/nginx/client_ca.pem');
    $c->reloadNGINX();
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Failed to update Client CA cert: ' . $@);
    $c->render(text => '', status => 400);
  }
});

$admin->post('/config/nginx/tls' => sub ($c) {
  $c->logInfo('Updating nginx TLS certs');
  eval{
    unless(defined($c->req->upload('cert')) &&
           defined($c->req->upload('key'))){
      $c->logError('Either cert or key not provied');
      return $c->render(text => '', status => 400);
    }
    $c->req->upload('cert')->move_to('/nginx/cert.pem');
    $c->req->upload('key')->move_to('/nginx/key.pem');
    $c->reloadNGINX();
    $c->render(text => '', status => 204);
  };
  if($@){
    $c->logError('Failed to update TLS certs: ' . $@);
    $c->render(text => '', status => 400);
  }
});

app->start;

__DATA__

@@ not_found.html.ep

@@ nginx_unconfigured.html.ep
user              nginx;
worker_processes  auto;

error_log  /dev/stderr warn;
pid        /etc/nginx/nginx.pid;

daemon     off;

events {
  worker_connections  1024;
}


http {
  include       /etc/nginx/mime.types;
  default_type  application/octet-stream;

  resolver 127.0.0.11;

  client_max_body_size    100M;
  client_body_buffer_size 100M;

  log_format  main  '[$request_id] $remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for"';

  access_log  /dev/stdout  main;

  sendfile                on;
  keepalive_timeout       65;

  server_tokens           off;

  server{
    listen      80 default_server;
    listen [::]:80 default_server;
    server_name    _;

    location /{
      proxy_set_header Request-ID $request_id;
      set $upstream "sdtp";
      proxy_pass http://$upstream:8080;
    }
  }
}

@@ nginx_configured.html.ep
user              nginx;
worker_processes  auto;

error_log  /dev/stderr warn;
pid        /etc/nginx/nginx.pid;

daemon     off;

events {
  worker_connections  1024;
}


http {
  include       /etc/nginx/mime.types;
  default_type  application/octet-stream;

  resolver 127.0.0.11;

  client_max_body_size    100M;
  client_body_buffer_size 100M;

  log_format  main  '[$request_id] $remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for"';

  access_log  /dev/stdout  main;

  sendfile                on;
  keepalive_timeout       65;

  server_tokens           off;

  map $ssl_client_verify $cert_uid {
    default "";
    SUCCESS $ssl_client_s_dn;
  }

  server{
    listen      80 default_server;
    listen [::]:80 default_server;
    server_name    _;

    location /{
      return 301 https://$host$request_uri;
    }
  }

  server {
    listen      443 ssl;
    listen [::]:443 ssl;

    ssl_certificate        /etc/nginx/cert.pem;
    ssl_certificate_key    /etc/nginx/key.pem;
    ssl_client_certificate /etc/nginx/client_ca.pem;

    ssl_verify_client      optional;

    location / {
      proxy_set_header Cert-UID   "$cert_uid";
      proxy_set_header Request-ID "$request_id";
      set $upstream "sdtp";
      proxy_pass http://$upstream:8080;
    }

    location /data {
      root /mnt;
      internal;
    }
  }
}
