package main

import (
	"fmt"
	"net/http"
	"os"
	yaml "gopkg.in/yaml.v3"
)

const getconfigUsage string = `No command-specific arguments are available.

This command will retrieve the current configuration settings from the SDTP
server and presents them as a YAML document.

This command requires administrative privileges on the server.`

func getconfigHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s getConfig\n\n", os.Args[0])
	fmt.Printf("%s\n", getconfigUsage)
	return nil
}

func getconfigCommand(ignored interface{}, args []string) error {
	if len(args) != 0 {
		return fmt.Errorf("This command requires 0 arguments.")
	}

	sdtp := SDTP()

	config, err, status := sdtp.GetConfig()
	if err != nil {
		switch status {
			case http.StatusUnauthorized:
				return fmt.Errorf("Cannot read configuration: Invalid or no credentials provided")

			case http.StatusForbidden:
				return fmt.Errorf("Cannot read configuration: Admin credentials not provided")

			default:
				return fmt.Errorf("Cannot read configuration: %s", err)
		}
	}

	buf, err := yaml.Marshal(config)
	if err != nil {
		return fmt.Errorf("Cannot marshal configuration from server: %s", err)
	}

	fmt.Print(string(buf))

	return nil
}
