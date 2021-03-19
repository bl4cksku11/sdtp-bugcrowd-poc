package main

import (
	"fmt"
	"net/http"
	"os"
)

const setconfigUsage string = `Where each flag is one of the following options:
  --maxfiles value
    Set the maximum number of files returned in listings for the download
    command. The value must be a positive integer.

  --cleanup seconds
    Set the cleanup interval used for determining when to check for expired
    files. The value given must be in seconds.

  --expiration seconds
    Set the default file expiration time in seconds since when it is added to
    the server. The value must be given in seconds. Each file can override this
    option at upload time by specifying a timestamp when the file expires.

This command will update the current configuration settings on the SDTP server.

This command requires administrative privileges on the server.`

func setconfigHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s setConfig --flag value [--flag value ...]\n\n", os.Args[0])
	fmt.Printf("%s\n", setconfigUsage)
	return nil
}

func setconfigCommand(flags interface{}, args []string) error {
	scFlags := flags.(*SetConfigFlags)
	done := false

	if len(args) != 0 {
		return fmt.Errorf("This command requires no arguments.")
	}

	sdtp := SDTP()

	if *scFlags.MaxFiles != 0 {
		if config.Dryrun || config.Verbose {
			fmt.Printf("Set max files in listing to %d\n", *scFlags.MaxFiles)
		}

		if !config.Dryrun {
			err, status := sdtp.SetMaxFiles(*scFlags.MaxFiles)
			done = true

			if err != nil {
				switch status {
					case http.StatusUnauthorized:
						return fmt.Errorf("Cannot set max files configuration: Invalid or no credentials provided")

					case http.StatusForbidden:
						return fmt.Errorf("Cannot set max files configuration: Admin credentials not provided")

					default:
						return fmt.Errorf("Cannot set max files configuration: %s", err)
				}
			}
		}
	}

	if *scFlags.CleanupInterval != 0 {
		if config.Dryrun || config.Verbose {
			fmt.Printf("Set file cleanup interval to %d\n", *scFlags.CleanupInterval)
		}

		if !config.Dryrun {
			err, status := sdtp.SetCleanupInterval(*scFlags.CleanupInterval)
			done = true

			if err != nil {
				switch status {
					case http.StatusUnauthorized:
						return fmt.Errorf("Cannot set cleanup interval: Invalid or no credentials provided")

					case http.StatusForbidden:
						return fmt.Errorf("Cannot set cleanup interval: Admin credentials not provided")

					default:
						return fmt.Errorf("Cannot set cleanup interval: %s", err)
				}
			}
		}
	}

	if *scFlags.Expiration != 0 {
		if config.Dryrun || config.Verbose {
			fmt.Printf("Set default file expiration interval to %d\n", *scFlags.Expiration)
		}

		if !config.Dryrun {
			err, status := sdtp.SetExpiration(*scFlags.Expiration)
			done = true

			if err != nil {
				switch status {
					case http.StatusUnauthorized:
						return fmt.Errorf("Cannot set expiration time: Invalid or no credentials provided")

					case http.StatusForbidden:
						return fmt.Errorf("Cannot set expiration time: Admin credentials not provided")

					default:
						return fmt.Errorf("Cannot set expiration time: %s", err)
				}
			}
		}
	}

	if !done {
		return fmt.Errorf("No configuration settings specified")
	}

	return nil
}
