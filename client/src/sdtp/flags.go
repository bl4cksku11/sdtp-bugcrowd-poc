package main

import (
	"flag"
	"fmt"
	"os"
	"path"
	"time"
)

type BasicFlags struct {
	Config *string
	Scheme *string
	Base *string
	Server *string
	Port *uint
	CACert *string
	Cert *string
	Key *string
	Verbose *bool
	DryRun *bool
	Help *bool
}

type UploadFlags struct {
	Checksum *string
	Location *string
	Tags *string
}

type DownloadFlags struct {
	Directory *string
	Retry *time.Duration
	Poll *time.Duration
	Workers *uint
}

type AddAccountFlags struct {
	Role *string
}

type SetConfigFlags struct {
	MaxFiles *uint
	CleanupInterval *uint
	Expiration *uint
}

func basicFlags(progName string) (*flag.FlagSet, *BasicFlags) {
	fs := flag.NewFlagSet(progName, flag.ExitOnError)
	bf := &BasicFlags {}

	home, err := os.UserHomeDir()
	if err != nil {
		fmt.Printf("Error retrieving user's home directory: %s\n", err)
		os.Exit(1)
	}

	bf.Config = fs.String("config", path.Join(home, ".sdtp.conf"), "Configuration file location (default: $HOME/.sdtp.conf)")
	bf.Scheme = fs.String("scheme", "", "Default URL scheme (http|https - default: https)")
	bf.Base = fs.String("base", "", "Base SDTP URL")
	bf.Server = fs.String("server", "", "SDTP server hostname")
	bf.Port = fs.Uint("port", 0, "Default port (default: 80 (http) or 443 (https))")
	bf.CACert = fs.String("cacert", "", "CA certificate file")
	bf.Cert = fs.String("cert", "", "User certificate file")
	bf.Key = fs.String("key", "", "Private key for user certificate")
	bf.Verbose = fs.Bool("verbose", false, "Print verbose program output")
	bf.DryRun = fs.Bool("dry-run", false, "Dry-run, print actions but do not perform them")
	bf.Help = fs.Bool("help", false, "Show help information")

	return fs, bf
}

func uploadFlags(fs *flag.FlagSet) *UploadFlags {
	uf := &UploadFlags {}

	uf.Checksum = fs.String("checksum", "", "Type of checksum (md5|sha256)")
	uf.Location = fs.String("location", "", "Location prefix")
	uf.Tags = fs.String("tags", "", "Tags to associate with the file, separated by commas")

	return uf
}

func downloadFlags(fs *flag.FlagSet) *DownloadFlags {
	df := &DownloadFlags {}

	df.Workers = fs.Uint("workers", ^uint(0), "Number of parallel download workers")
	df.Retry = fs.Duration("retry", -1, "Retry interval")
	df.Poll = fs.Duration("poll", -1, "Polling interval (0 to run once)")
	df.Directory = fs.String("directory", "", "Directory to download into")

	return df
}

func addAccountFlags(fs *flag.FlagSet) *AddAccountFlags {
	af := &AddAccountFlags {}

	af.Role = fs.String("role", "subscriber", "Role for the new user (subscriber|provider|admin - default: subscriber)")

	return af
}

func setConfigFlags(fs *flag.FlagSet) *SetConfigFlags {
	cf := &SetConfigFlags {}

	cf.MaxFiles = fs.Uint("maxfiles", 0, "Maximum number of files to allow in listings")
	cf.CleanupInterval = fs.Uint("cleanup", 0, "Cleanup interval for removing expired files (in seconds)")
	cf.Expiration = fs.Uint("expiration", 0, "File expiration time (in seconds)")

	return cf
}
