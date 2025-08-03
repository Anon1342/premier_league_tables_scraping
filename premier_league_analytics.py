from airflow import DAG
from datetime import timedelta, datetime
import json
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.providers.amazon.aws.sensors.s3 import S3KeySensor
# from airflow.contrib.operators.snowflake_operator import SnowFlakeOperator
# from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
import requests


# with open('/home/ubuntu/airflow/config_api.json','r') as config_file:
#     api_host_key = json.load(config_file)

now = datetime.now()
dt_now_string = now.strftime("%d%m%Y")

s3_bucket = 'cleaned-data-zone-csv-bucket-learn'

def extract_premier_league_data(**kwargs):
    url = kwargs['url']
    # headers = kwargs['headers']
    querystring = kwargs['querystring']
    dt_string = kwargs['date_string']

    response = requests.get(url, params = querystring)
    response_data = response.json()

    #specifying the output of the file
    output_file_path = f"/home/ubuntu/premier_league_response_data_{dt_string}.json"
    file_str = f'premier_league_response_data_{dt_string}.csv'


    with open(output_file_path,'w') as output_file:
        json.dump(response_data, output_file, indent = 4)
    output_list = [output_file_path,file_str]
    return output_list




default_args = {
    'owner':'airflow',
    'depends_on_past': False,
    'start_date': datetime(2024,7,1),
    'email':['my_email@gmail.com'],
    'email_on_failure':False,
    'email_on_rery':False,
    'retries':2,
    'retry_delay':timedelta(seconds=15)
}


with DAG('premier_league_analytics_dag',
    default_args = default_args,
    # schedule_interval = '@daily',
    schedule_interval='@daily',
    catchup=False) as dag:

    extract_premier_league_data_var = PythonOperator(
        task_id = 'tsk_extract_premier_league_data_var',
        python_callable= extract_premier_league_data,
        op_kwargs = {'url': 'http://localhost:8000/premier-league-table','querystring':{"season": "2020/21"}, 'date_string':dt_now_string }
    )

    load_to_s3 = BashOperator(
        task_id = 'tsk_load_to_s3',
        bash_command = 'aws s3 mv {{ti.xcom_pull("tsk_extract_premier_league_data_var")[0]}} s3://etl-project-buckett',
    )

    

    # truncate_table = SnowflakeOperator(
    # task_id="truncate_snowflake_table",
    # snowflake_conn_id='conn_id_snowflake',
    # sql='TRUNCATE TABLE estate_database.new_players_schema.season_info'
    #  )


    is_file_in_s3_available = S3KeySensor(
        task_id='tsk_is_file_in_s3_available',
        bucket_key='{{ti.xcom_pull("tsk_extract_premier_league_data_var")[1]}}',
        bucket_name=s3_bucket,
        aws_conn_id='aws_s3_conn',
        wildcard_match=False,  # Set this to True if you want to use wildcards in the prefix
        timeout=60,  # Optional: Timeout for the sensor (in seconds)
        poke_interval=5,  # Optional: Time interval between S3 checks (in seconds)
        )


    



    create_table = SnowflakeOperator(
        task_id = "create_snowflake_table",
        snowflake_conn_id = 'conn_id_snowflake',

        sql = '''
            DROP TABLE IF EXISTS season_info;
            CREATE TABLE season_info(
                Position NUMERIC PRIMARY KEY ,
                Club TEXT ,
                Played NUMERIC ,
                Won NUMERIC ,
                Drawn  NUMERIC,
                Lost TEXT,
                GF NUMERIC ,
                GA NUMERIC,
                GD NUMERIC,
                Points NUMERIC,
                Form TEXT
                
                
            )
        '''
    )

    
    copy_csv_into_snowflake_table = SnowflakeOperator(
            task_id = "tsk_copy_csv_into_snowflake_table",
            snowflake_conn_id = 'conn_id_snowflake',
            # sql = '''COPY INTO estate_database.new_players_schema.season_info from @estate_database.new_players_schema.snowflake_ext_stage_yml FILE_FORMAT = csv_format
            #        '''
            sql='''
        COPY INTO estate_database.new_players_schema.season_info
        FROM @estate_database.new_players_schema.snowflake_ext_stage_yml
        FILE_FORMAT = (TYPE = CSV, FIELD_OPTIONALLY_ENCLOSED_BY = '"', SKIP_HEADER = 1, FIELD_DELIMITER = ',')
    '''
    )

    


    
    extract_premier_league_data_var >> load_to_s3  >> is_file_in_s3_available  >> create_table >> copy_csv_into_snowflake_table