package main

import (
	"os"
	"time"
	yaml "gopkg.in/yaml.v3"
)

type Config struct {
	Scheme    string
	Server    string
	Port      uint
	Base      string

	CACert    string `yaml:"cacert"`
	Cert      string
	Key       string

	Verbose   bool
	Dryrun    bool

	// download
	num       string
	Retry     time.Duration
	Poll      time.Duration
	Workers   uint
	Directory string

	// upload
	Checksum  string
	Location  string
	Tags      map[string]interface{}
}

var (
	config Config
)

func ReadConfig(filename string, opts *BasicFlags) error {
	file, err := os.Open(filename)
	if err != nil {
		if os.IsNotExist(err) {
			return nil
		}

		return err
	}

	decoder := yaml.NewDecoder(file)

	if err = decoder.Decode(&config); err != nil {
		return err
	}

	// Bring in the command line options, which will override the settings from
	// the config file
	if *opts.Scheme != "" {
		config.Scheme = *opts.Scheme
	}

	if *opts.Base != "" {
		config.Base = *opts.Base
	}

	if *opts.Server != "" {
		config.Server = *opts.Server
	}

	if *opts.Port != 0 {
		config.Port = *opts.Port
	}

	if *opts.CACert != "" {
		config.CACert = *opts.CACert
	}

	if *opts.Cert != "" {
		config.Cert = *opts.CACert
	}

	if *opts.Key != "" {
		config.Key = *opts.Key
	}

	if *opts.Verbose {
		config.Verbose = true
	}

	if *opts.DryRun {
		config.Dryrun = true
	}

	return nil
}
