package main

import (
	"fmt"
	"net/http"
	"os"
)

const setcacertUsage string = `Where certfile.pem is a PEM format certificate file.

No other command-specific arguments are available.

This command will set the CA certificate that user certificates are verified
against on the SDTP server. Usually, this command should only be used when doing
the initial setup of the SDTP server. Changing the CA certificate on a running
server will likely result in all existing users being unable to access the
server.

This command requires administrative privileges on the server.`

func setcacertificateHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s setCACertificate certfile.pem\n\n", os.Args[0])
	fmt.Printf("%s\n", setcacertUsage)
	return nil
}

func setcacertificateCommand(ignored interface{}, args []string) error {
	if len(args) != 1 {
		return fmt.Errorf("This command requires a CA certificate filename.")
	}

	if config.Dryrun || config.Verbose {
		fmt.Printf("Set CA certificate for server to file '%s'\n", args[0])
	}

	if !config.Dryrun {
		sdtp := SDTP()

		err, status := sdtp.SetCACertificate(args[0])
		if err != nil {
			switch status {
				case http.StatusUnauthorized:
					return fmt.Errorf("Cannot set certificate: Invalid or no credentials provided")

				case http.StatusForbidden:
					return fmt.Errorf("Cannot set certificate: Admin credentials not provided")

				default:
					return fmt.Errorf("Cannot set certificate: %s", err)
			}
		}
	}

	return nil
}
