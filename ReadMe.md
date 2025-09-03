# Info 
This is basically completly copied from here: https://github.com/stac-utils/stac-fastapi-pgstac.git

I just removed all the stuff that isnt needed to run the program. Keeping it simple for now.

Nginx support will be added back later on.

# Using
Make sure docker is up and running by typing:
"docker"

Then run: "docker compose up"

The site should now be active at: http://localhost:8082

To reach OpenApi: http://localhost:8082/api.html

To stop the docker container run "docker compose down"

# Upload and Delete

To delete a collection type
curl -X DELETE http://localhost:8082/collections/dop20-germany


# open Geoserver

http://localhost:8080/geoserver