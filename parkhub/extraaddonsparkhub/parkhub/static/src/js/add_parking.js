$(document).ready(function(){
    $('#new_parking').show()

    $(".booknow").click(function(){
        var datetime = new Date();
        datetime.setHours(datetime.getHours() + 5);
        datetime.setMinutes(datetime.getMinutes() + 30);
        var currentdatetime = datetime.toISOString().slice(0,16);
       $("#checkin").val(currentdatetime)
    })
    
    $("#new_parking").submit(function(e){
        e.preventDefault();
            if ($('#checkin').val() > $('#checkout').val()) {
                alert('Check-out time cannot be smaller than Check-in time');
            }
            else{
                console.log('hello2')
                var parking_data=$(this).serializeArray();
                var filtered_data={}
                parking_data.forEach(function(key,value){
                    filtered_data[key.name]=key.value
                });
                var json_data=JSON.stringify({
                        jsonpc:'2.0',
                        method:'call',
                        params:{
                            model:'parking.booking',
                            method:'create',
                            args:[filtered_data]
                        }    
                });
                $.ajax({
                    url:'/create-booking-new/',
                    type:'POST',
                    data:json_data,
                    contentType:'application/json,charset',
                    dataType:'json',
                    success: function(response){
                        $("#newdiv").empty();
                        $('#newdiv').append(response.result)
                        $('#new_parking').get(0).reset()
                        $('#invoice').modal('show'); 
                    }
                })
            }

        
    });
});