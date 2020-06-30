#!/usr/bin/env perl

use Mojolicious::Lite -signatures;
use Mojo::Pg;
use Mojo::SQLite;

plugin 'Config' => { file => '../conf/sdtp.conf' };

helper logInfo => sub ($c, $message) { $c->app->log->info('[' . $c->stash('requestID') . '] ' . $message) };

if(app->config('database') eq 'sqlite') {
  helper pg => sub ($c) { state $pg = Mojo::SQLite->new('db.sqlite') };
}elsif(app->config('database') eq 'postgres') {
  helper pg => sub ($c) { state $pg = Mojo::Pg->new('postgresql://?service=sdtp') };
};

under '/sdtp/v1' => sub ($c) {
  $c->stash(requestID => $c->req->headers->header('Request-ID') // $c->req->request_id); # Set to Request ID set by upstream or Mojo internal one if no upstream
  $c->stash(username => $c->req->headers->header('Cert-UID'));
  $c->res->headers->add('SDTP-TransactionID', $c->stash('requestID'));
  $c->stash('username') ? $c->logInfo('User Authentication set to ' . $c->stash('username')) : $c->logInfo('Unauthenticated user');
};

get '/' => sub ($c) {
  return $c->render(json => { status => 'running' });
};

get '/files' => sub ($c) {
  if(!defined($c->stash('username'))) {
    return $c->rendered(403);
  }

  my $args = $c->req->url->query->to_hash;

  my $maxFiles = delete %$args{maxfiles} // $c->config('maxFiles');
  $maxFiles = ($maxFiles, $c->config('maxFiles'))[$maxFiles > $c->config('maxFiles')]; # Min

  my $startFileID = delete %$args{startfileid} // 0;

  my $tags = [ map { "$_=$args->{$_}" } keys %$args ];

  my $db = $c->pg->db;

  # Base query to get all files for username
  my $baseQuery = 'select file.fid as fileid, filename as name, checksum, filesize as size, expires, extra from account, file, subfiles where account.uid = subfiles.uid and file.fid = subfiles.fid and account.username = ?';
  my $baseArgs = [ $c->stash('username') ];

  # if tags is not empty filter by tags that match query
  #if(scalar(@{$tags}) > 0){
  #  $baseQuery .= ' and ? <@ tags';
  #  push(@{$baseArgs}, $tags);
  #}

  # Limit to max files and start at file ID
  $baseQuery .= ' and file.fid > ? order by file.fid limit ?';
  push(@{$baseArgs}, $startFileID, $maxFiles);

  eval {
    my $fileList = $db->query($baseQuery, @$baseArgs)->hashes;
    return $c->render(json => $fileList);
  };
  if($@) {
    $c->logInfo('Error performing DB Query: ' . $@);
    return $c->render(text => '', status => 404);
  }
};

app->start
