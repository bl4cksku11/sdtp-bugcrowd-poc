package main

import (
	"fmt"
	"net/http"
	"os"
)

const settlscertUsage string = `Where certfile.pem is a PEM format certificate file and keyfile.pem is a PEM
format private key file.

No other command-specific arguments are available.

This command will set the TLS certificate that is used for https communication
on the SDTP server. Usually, this command should only be used when doing the
initial setup of the SDTP server or when the existing certificate expires.

This command requires administrative privileges on the server.`

func settlscertificateHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s setTLSCertificate certfile.pem keyfile.pem\n\n", os.Args[0])
	fmt.Printf("%s\n", settlscertUsage)
	return nil
}

func settlscertificateCommand(ignored interface{}, args []string) error {
	if len(args) != 2 {
		return fmt.Errorf("This command requires a TLS certificate and a private key filename.")
	}

	if config.Dryrun || config.Verbose {
		fmt.Printf("Set TLS certificate to '%s' and private key to '%s'\n", args[0], args[1])
	}

	if !config.Dryrun {
		sdtp := SDTP()

		err, status := sdtp.SetTLSCertificate(args[0], args[1])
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
