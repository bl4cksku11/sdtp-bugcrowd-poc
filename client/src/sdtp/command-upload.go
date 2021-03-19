package main

import (
	"fmt"
	"os"
	"strings"
)

const uploadUsage string = `Where filename is a single file to add to the server and each flag is one of
the following options:

  --checksum sha256|md5
    Sets the checksum used on the file to use the specified algorithm.

  --location prefix
    Sets the prefix where subscribers can download the file from. This should
    generally be a https or http URL, without the filename portion (the filename
    will be added automatically).

  --tags key=value[,key=value[,...]]
    Sets tags and their values for the file. Each entry must be separated by a
    comma.

This command will add the specified file to the SDTP server with the specified
checksum algorithm, location, and tags. Any values not specified on the command
line will be given the default values set in the configuration file.

This command requires the provider or admin role on the server.`

func uploadHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s upload [flags] fileame\n\n", os.Args[0])
	fmt.Printf("%s\n", uploadUsage)
	return nil
}

func uploadCommand(flags interface{}, args []string) error {
	uploadFlags := flags.(*UploadFlags)

	// Override config options with those provided on the command line
	if *uploadFlags.Checksum != "" {
		config.Checksum = *uploadFlags.Checksum
	}

	if *uploadFlags.Location != "" {
		config.Location = *uploadFlags.Location
	}

	if *uploadFlags.Tags != "" {
		config.Tags = make(map[string]interface{})
		for _, tag := range strings.Split(*uploadFlags.Tags, ",") {
			parts := strings.Split(tag, "=")
			if len(parts) != 2 {
				return fmt.Errorf("Tag must be a 'key=value' pair : ", tag)
			}

			config.Tags[parts[0]] = parts[1]
		}
	}

	if config.Checksum != "md5" &&
		config.Checksum != "sha256" {
		return fmt.Errorf("Unknown checksum type: ", config.Checksum)
	}

	filenames := args

	if len(filenames) < 1 {
		return fmt.Errorf("No files to upload")
	}

	filelist := buildFilelist(filenames)

	if len(filelist.Files) < 1 {
		return nil
	}

	if config.Dryrun {
		fmt.Printf("Dry run upload file list:\n")
		filelist.Print()
	} else {
		if config.Verbose {
			fmt.Printf("Upload list of files...:\n")
			filelist.Print()
		}

		sdtp := SDTP()
		err, _ := sdtp.PutFileList(filelist)
		if err == nil && config.Verbose {
			fmt.Printf("Uploaded all files\n")
		}

		return err
	}

	return nil
}
