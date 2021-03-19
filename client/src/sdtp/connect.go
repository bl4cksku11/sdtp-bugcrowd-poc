package main

import (
	"fmt"
	"os"
	"gitlab.modaps.eosdis.nasa.gov/infrastructure/APS/containers/sdtp/client/src/sdtp/client"
)

var (
	base       string
	connection client.Connection
)

//----------------------------------------------------------------------
// Using the configuration variables, establish a new SDTP client
// If configuration incorrect, exit with fatal error
//----------------------------------------------------------------------
func SDTP() client.Connection {
	if base == "" {
		if config.Base != "" {
			base = config.Base
		} else if config.Server == "" {
			fmt.Fprintf(os.Stderr, "Must specify server or base\n")
			os.Exit(1)
		} else if config.Port == 0 {
			base = fmt.Sprintf("%s://%s/", config.Scheme, config.Server)
		} else {
			base = fmt.Sprintf("%s://%s:%d/", config.Scheme, config.Server,
			                   config.Port)
		}
		var err error
		connection, err = client.Connect(config.CACert, config.Cert, config.Key,
		                                 base)
		if err != nil {
			fmt.Fprintf(os.Stderr, "Error connecting to server: %s\n", err)
			os.Exit(1)
		}
	}
	return connection
}
