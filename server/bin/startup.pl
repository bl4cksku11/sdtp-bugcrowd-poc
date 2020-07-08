#!/usr/bin/env perl

use Mojolicious::Lite -signatures;
use Mojo::Pg;
use Mojo::SQLite;

plugin 'Config' => { file => '../conf/sdtp.conf' };

helper logDebug => sub ($c, $message) { $c->app->log->debug('[' . $c->stash('requestID') . '] ' . $message) };
helper logInfo  => sub ($c, $message) { $c->app->log->info ('[' . $c->stash('requestID') . '] ' . $message) };
helper logError => sub ($c, $message) { $c->app->log->error('[' . $c->stash('requestID') . '] ' . $message) };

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
   $c->logDebug('File ' . $file->{fileid} . ' has ' . scalar(%{$file->{tags}}) . ' tags');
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
  for(my $counter = 0; $counter < scalar(@${tags}); $counter++){
    $tagLimit[$counter] = 'select ? as tag';
  }
  my $tagLimitQuery = join(' union all ', @tagLimit);

  $c->logDebug('Tag limit is "' . $tagLimitQuery . '"');

  my $query = qq{
    select fid as fileid, filename as name, checksum, filesize as size, expires, extra from file where fid in (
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

if(app->config('database') eq 'sqlite') {
  helper pg => sub ($c) { state $pg = Mojo::SQLite->new('db.sqlite') };
}elsif(app->config('database') eq 'postgres') {
  helper pg => sub ($c) { state $pg = Mojo::Pg->new('postgresql://?service=sdtp') };
};

under '/sdtp/v1' => sub ($c) {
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

get '/' => sub ($c) {
  return $c->render(json => { status => 'running' });
};

get '/files' => sub ($c) {
  my $args = $c->req->url->query->to_hash;

  my $maxFiles = delete %$args{maxfiles} // $c->config('maxFiles');
  $maxFiles = ($maxFiles, $c->config('maxFiles'))[$maxFiles > $c->config('maxFiles')]; # Min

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
};

get '/files/:fileid' => [ fileid => qr/\d+/ ] => sub ($c) {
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
};

del '/files/:fileid' => [ fileid => qr/\d+(?:-\d+)?/ ] => sub ($c) {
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
};

app->start;

__DATA__

@@ not_found.html.ep

# This line is to force empty not_found template above it
