package main

import (
	"fmt"
	"os"
	"gitlab.modaps.eosdis.nasa.gov/infrastructure/APS/containers/sdtp/client/src/sdtp/client"
)

const putUsage string = `Where each filename is a YAML file of file metadata to add to the server.

No other command-specific arguments are available.

This command will parse the specified YAML file(s) to find files to add to add
to the SDTP server. Each file specified in the YAML file(s) will be added to
the server with the metadata specified along the file.

This command requires the provider or admin role on the server.`

func putHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s put fileame [filename ...]\n\n", os.Args[0])
	fmt.Printf("%s\n", putUsage)
	return nil
}

func putCommand(ignored interface{}, args []string) error {
	if len(args) != 1 || args[0] == "" {
		return fmt.Errorf("Must supply at least one filename")
	}

	filename := args[0]
	filelist, err := client.ParseYAML(filename)

	if err != nil {
		return fmt.Errorf("Cannot put file list: %s", err)
	} else if config.Dryrun {
		fmt.Printf("Dry run file list for put:\n")
		filelist.Print()
	} else {
		sdtp := SDTP()
		err, _ := sdtp.PutFileList(filelist)

		if err == nil && config.Verbose {
			fmt.Printf("Uploaded all files successfully\n")
		}

		if err != nil {
			return fmt.Errorf("Error uploading file list: %s", err)
		}
	}

	return nil
}
