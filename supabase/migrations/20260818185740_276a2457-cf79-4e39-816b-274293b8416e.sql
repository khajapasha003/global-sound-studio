-- Allow authenticated users (admin) to manage all objects in the 'media' bucket
CREATE POLICY "Admin manage media" 
ON storage.objects 
FOR ALL 
TO authenticated 
USING (bucket_id = 'media');
